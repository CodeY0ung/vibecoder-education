# 카카오 로그인. 닉네임과 id만 받고 토큰은 보관하지 않는다
from urllib.parse import urlencode

import httpx

from apps.accounts.app.ports.output import IdentityProvider
from apps.accounts.domain.account import LoginFailed, NotConfigured, Profile

_FAILED = "카카오 로그인에 실패했습니다. 다시 시도해 주세요."


class KakaoOAuth(IdentityProvider):
    def __init__(
        self, client_id: str, client_secret: str, callback_url: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._client_id = client_id  # REST API 키
        self._client_secret = client_secret  # 클라이언트 시크릿을 켰을 때만 필요
        self._callback_url = callback_url
        self._transport = transport

    def authorize_url(self, state: str, repo: bool = False) -> str:
        # repo는 GitHub 전용이라 무시한다
        if not self._client_id:
            raise NotConfigured("카카오 로그인이 아직 설정되지 않았습니다.")
        query = urlencode({
            "client_id": self._client_id, "redirect_uri": self._callback_url, "response_type": "code",
            "scope": "profile_nickname", "state": state,
        })
        return f"https://kauth.kakao.com/oauth/authorize?{query}"

    async def profile(self, code: str) -> Profile:
        data = {"grant_type": "authorization_code", "client_id": self._client_id,
                "redirect_uri": self._callback_url, "code": code}
        if self._client_secret:
            data["client_secret"] = self._client_secret
        try:
            async with httpx.AsyncClient(timeout=15, transport=self._transport) as client:
                granted = await client.post("https://kauth.kakao.com/oauth/token", data=data)
                token = granted.json().get("access_token") if granted.status_code == 200 else None
                if not token:
                    raise LoginFailed(_FAILED)
                found = await client.get("https://kapi.kakao.com/v2/user/me", headers={"Authorization": f"Bearer {token}"})
                user = found.json() if found.status_code == 200 else {}
        except (httpx.HTTPError, ValueError, AttributeError) as error:
            raise LoginFailed(_FAILED) from error
        if not user.get("id"):
            raise LoginFailed(_FAILED)
        nickname = ((user.get("kakao_account") or {}).get("profile") or {}).get("nickname")
        return Profile("kakao", str(user["id"]), nickname or "카카오 사용자")
