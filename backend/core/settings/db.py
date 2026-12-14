"""DB의 환경 설정. 박소연 담당."""
from pydantic_settings import BaseSettings


class DbSettings(BaseSettings):
    database_url: str = ""
