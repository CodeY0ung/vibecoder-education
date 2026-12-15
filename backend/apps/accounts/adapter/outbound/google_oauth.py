# Google 로그인(OpenID Connect). 이름과 id만 받고 토큰은 보관하지 않는다
from urllib.parse import urlencode

import httpx

from apps.accounts.app.ports.output import IdentityProvider
from apps.accounts.domain.account import LoginFailed, NotConfigured, Profile

_FAILED = "Google 로그인에 실패했습니다. 다시 시도해 주세요."


class GoogleOAuth(IdentityProvider):
    def __init__(
        self, client_id: str, client_secret: str, callback_url: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._callback_url = callback_url
        self._transport = transport

    def authorize_url(self, state: str, repo: bool = False) -> str:
        # repo는 GitHub 전용이라 무시한다
        if not self._client_id or not self._client_secret:
            raise NotConfigured("Google 로그인이 아직 설정되지 않았습니다.")
        query = urlencode({
            "client_id": self._client_id, "redirect_uri": self._callback_url, "response_type": "code",
            "scope": "openid profile", "state": state, "prompt": "select_account",
        })
        return f"https://accounts.google.com/o/oauth2/v2/auth?{query}"

    async def profile(self, code: str) -> Profile:
        try:
            async with httpx.AsyncClient(timeout=15, transport=self._transport) as client:
                granted = await client.post(
                    "https://oauth2.googleapis.com/token",
                    data={"code": code, "client_id": self._client_id, "client_secret": self._client_secret,
                          "redirect_uri": self._callback_url, "grant_type": "authorization_code"},
                )
                token = granted.json().get("access_token") if granted.status_code == 200 else None
                if not token:
                    raise LoginFailed(_FAILED)
                found = await client.get(
                    "https://openidconnect.googleapis.com/v1/userinfo", headers={"Authorization": f"Bearer {token}"}
                )
                user = found.json() if found.status_code == 200 else {}
        except (httpx.HTTPError, ValueError, AttributeError) as error:
            raise LoginFailed(_FAILED) from error
        if not user.get("sub"):
            raise LoginFailed(_FAILED)
        return Profile("google", str(user["sub"]), user.get("name") or "Google 사용자")
