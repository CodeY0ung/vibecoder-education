"""GitHub 토큰을 DB에 넣기 전에 잠그고, 꺼낼 때 푼다. 방식은 Fernet(AES 암호화와 위조 검사)."""
import logging

from cryptography.fernet import Fernet, InvalidToken

logger = logging.getLogger(__name__)


class TokenBox:
    def __init__(self, key: str = "") -> None:
        if not key:
            logger.warning(
                "TOKEN_ENCRYPTION_KEY가 비어 있어 임시 키를 씁니다. 서버를 다시 켜면 저장한 토큰은 읽지 못합니다."
            )
            key = Fernet.generate_key().decode()
        self._fernet = Fernet(key.encode())  # 형식이 틀린 키면 여기서 ValueError

    def seal(self, token: str) -> bytes:
        return self._fernet.encrypt(token.encode())

    def unseal(self, sealed: bytes) -> str | None:
        """키가 바뀌었거나 값이 망가졌으면 None. 사용자는 GitHub을 다시 연결하면 된다."""
        try:
            return self._fernet.decrypt(sealed).decode()
        except InvalidToken:
            return None
