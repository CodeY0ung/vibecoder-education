"""GitHub OAuth. 평소에는 read:user만 받고, 비공개 저장소를 연결할 때만 repo를 받는다(OAuth App은 읽기만 따로 받을 수 없다)."""
from urllib.parse import urlencode

import httpx

from apps.accounts.app.ports.output import IdentityProvider
from apps.accounts.domain.account import LoginFailed, NotConfigured, Profile

_FAILED = "GitHub 로그인에 실패했습니다. 다시 시도해 주세요."


class GitHubOAuth(IdentityProvider):
    def __init__(
        self, client_id: str, client_secret: str, callback_url: str,
        transport: httpx.AsyncBaseTransport | None = None, app: tuple[str, str, str] = ("", "", ""),
    ) -> None:
        # app: (slug, client_id, client_secret). 있으면 비공개 저장소는 App의 읽기 전용 권한으로 받는다
        self._app = app if all(app) else None
        self._client_id = client_id
        self._client_secret = client_secret
        self._callback_url = callback_url
        self._transport = transport

    def authorize_url(self, state: str, repo: bool = False) -> str:
        if not self._client_id or not self._client_secret:
            raise NotConfigured("GitHub 로그인이 아직 설정되지 않았습니다.")
        if repo and self._app:  # App으로 로그인한다. 저장소를 아직 고르지 않았으면 콜백에서 고르는 화면으로 보낸다
            query = urlencode({"client_id": self._app[1], "redirect_uri": self._callback_url, "state": state})
            return f"https://github.com/login/oauth/authorize?{query}"
        query = urlencode({
            "client_id": self._client_id, "redirect_uri": self._callback_url, "scope": "read:user repo" if repo else "read:user", "state": state,
        })
        return f"https://github.com/login/oauth/authorize?{query}"

    async def profile(self, code: str) -> Profile:
        try:
            async with httpx.AsyncClient(timeout=15, transport=self._transport) as client:
                # code는 발급한 앱의 키로만 바꿀 수 있다. OAuth App에서 안 되면 GitHub App(저장소 연결)으로 바꾼다
                apps = [(self._client_id, self._client_secret, False)]
                if self._app:
                    apps.append((self._app[1], self._app[2], True))
                token, scopes, from_app = None, set(), False
                for client_id, secret, from_app in apps:
                    granted = await client.post(
                        "https://github.com/login/oauth/access_token",
                        headers={"Accept": "application/json"},
                        data={"client_id": client_id, "client_secret": secret, "code": code},
                    )
                    body = granted.json() if granted.status_code == 200 else {}
                    token = body.get("access_token")
                    # 사용자가 실제로 허락한 권한. 요청한 것과 다를 수 있어 응답을 믿는다
                    scopes = {name.strip() for name in str(body.get("scope") or "").split(",")}
                    if token:
                        break
                if not token:
                    raise LoginFailed(_FAILED)
                found = await client.get(
                    "https://api.github.com/user",
                    headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                             "User-Agent": "repository-analyzer"},
                )
                user = found.json() if found.status_code == 200 else {}
                installed = True
                if from_app:  # App 토큰은 App을 설치한 저장소만 읽는다
                    listed = await client.get(
                        "https://api.github.com/user/installations",
                        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                 "User-Agent": "repository-analyzer"},
                    )
                    installed = listed.status_code == 200 and listed.json().get("total_count", 0) > 0
        except (httpx.HTTPError, ValueError, AttributeError) as error:
            raise LoginFailed(_FAILED) from error
        if not user.get("id"):
            raise LoginFailed(_FAILED)
        name = user.get("name") or user.get("login") or "GitHub 사용자"
        # App 토큰은 사용자가 고른 저장소만 읽기 전용으로 읽는다
        if from_app and not installed:
            return Profile("github", str(user["id"]), name, token,
                           install_url=f"https://github.com/apps/{self._app[0]}/installations/new")
        return Profile("github", str(user["id"]), name, token, repo_access=from_app or "repo" in scopes)
