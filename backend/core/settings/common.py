"""모두가 쓰는 환경 설정. 공통이라 바꾸기 전에 팀에 알린다."""
from pydantic_settings import BaseSettings


class CommonSettings(BaseSettings):
    app_name: str = "vibecoder-education"
    frontend_base_url: str = "http://localhost:3000"
    backend_base_url: str = "http://localhost:8000"  # OAuth 콜백 주소를 만들 때 쓴다
    llm_provider: str = "anthropic"  # 개발할 때만 claude-cli (Claude Code 헤드리스)
    llm_api_key: str = ""
    llm_model: str = ""
