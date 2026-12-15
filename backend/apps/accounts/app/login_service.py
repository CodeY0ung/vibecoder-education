"""제공사 로그인의 시작과 끝. 세션은 inbound에서 core/auth.py로 만든다."""
import secrets

from apps.accounts.app.ports.output import IdentityProvider
from apps.accounts.domain import account as rules
from apps.accounts.domain.account import Profile


class LoginService:
    def __init__(
        self, github: IdentityProvider, google: IdentityProvider | None = None, kakao: IdentityProvider | None = None
    ) -> None:
        others = {"google": google, "kakao": kakao}
        self._providers = {"github": github, **{name: p for name, p in others.items() if p}}

    def start(self, provider: str, repo: bool = False) -> tuple[str, str]:
        """(제공사 화면 주소, 쿠키에 넣어 둘 state). repo면 비공개 저장소 권한도 받는다."""
        rules.check_provider(provider)
        if provider not in self._providers:
            raise rules.NotConfigured("아직 설정되지 않은 로그인 방식입니다.")
        state = secrets.token_urlsafe(24)
        return self._providers[provider].authorize_url(state, repo), state

    async def finish(self, provider: str, code: str | None, state: str | None, sent_state: str | None) -> Profile:
        rules.check_provider(provider)
        if not code or not rules.same_state(sent_state, state):
            raise rules.LoginFailed("로그인을 확인하지 못했습니다. 다시 시도해 주세요.")
        if provider not in self._providers:
            raise rules.NotConfigured("아직 설정되지 않은 로그인 방식입니다.")
        return await self._providers[provider].profile(code)
