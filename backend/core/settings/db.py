"""DB의 환경 설정. 박소연 담당."""
from pydantic_settings import BaseSettings


class DbSettings(BaseSettings):
    database_url: str = ""  # sqlite:///경로. 비면 backend/data/app.sqlite3
    # GitHub 토큰 암호화 키(Fernet). 만들기: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    # 비면 서버를 켤 때마다 임시 키를 써서, 다시 켜면 저장한 토큰을 읽지 못한다(개발용).
    token_encryption_key: str = ""
