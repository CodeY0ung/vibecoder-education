"""환경 설정. 환경 변수는 이 파일에서만 읽는다."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=Path(__file__).resolve().parents[1] / ".env", extra="ignore")

    app_name: str = "vibecoder-education"
    frontend_base_url: str = "http://localhost:3000"
    backend_base_url: str = "http://localhost:8000"  # OAuth 콜백 주소를 만들 때 쓴다
    llm_provider: str = "anthropic"  # 개발할 때만 claude-cli (Claude Code 헤드리스)
    llm_api_key: str = ""
    llm_model: str = ""
    github_token: str = ""
    database_url: str = ""
    metrics_db: str = ""  # 사용 지표 파일. 비우면 backend/data/metrics.sqlite3
    admin_users: str = ""  # 관리자 화면을 볼 사용자 id. 쉼표로 구분 (예: github:12345)
    session_secret: str = ""
    github_client_id: str = ""
    github_client_secret: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    kakao_client_id: str = ""
    kakao_client_secret: str = ""


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
