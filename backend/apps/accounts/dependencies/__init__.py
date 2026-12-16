from functools import lru_cache

from apps.accounts.adapter.outbound.github_oauth import GitHubOAuth
from apps.accounts.adapter.outbound.google_oauth import GoogleOAuth
from apps.accounts.adapter.outbound.kakao_oauth import KakaoOAuth
from apps.accounts.app.login_service import LoginService
from core.config import get_settings


@lru_cache(maxsize=1)
def get_login_service() -> LoginService:
    settings = get_settings()
    base = f"{settings.backend_base_url.rstrip('/')}/api/auth"
    return LoginService(
        GitHubOAuth(
            settings.github_client_id, settings.github_client_secret, f"{base}/github/callback",
            app=(settings.github_app_slug, settings.github_app_client_id, settings.github_app_client_secret),
        ),
        GoogleOAuth(settings.google_client_id, settings.google_client_secret, f"{base}/google/callback"),
        KakaoOAuth(settings.kakao_client_id, settings.kakao_client_secret, f"{base}/kakao/callback"),
    )
