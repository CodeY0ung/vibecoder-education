"""저장소 가져오기와 로그인·계정의 환경 설정. 정보남 담당."""
from pydantic_settings import BaseSettings


class InputSettings(BaseSettings):
    github_token: str = ""
    session_secret: str = ""
    github_client_id: str = ""
    github_client_secret: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    kakao_client_id: str = ""
    kakao_client_secret: str = ""
