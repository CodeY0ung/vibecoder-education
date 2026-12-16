"""저장소 가져오기와 로그인·계정의 환경 설정. 정보남 담당."""
from pydantic_settings import BaseSettings


class InputSettings(BaseSettings):
    github_token: str = ""
    session_secret: str = ""
    github_client_id: str = ""
    github_client_secret: str = ""
    # 비공개 저장소 읽기용 GitHub App. 저장소 내용 읽기 전용이고 사용자가 허락할 저장소를 고른다
    github_app_slug: str = ""
    github_app_client_id: str = ""
    github_app_client_secret: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    kakao_client_id: str = ""
    kakao_client_secret: str = ""
