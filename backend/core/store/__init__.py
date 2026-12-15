"""로그인 저장 창구 (박소연 담당). 로그인 코드는 get_store()로 받아 쓴다.

    from core.store import get_store
    store = get_store()
    member = store.find_or_create_member("github", "12345", "소연")

테스트에서는 SqliteStore(":memory:", TokenBox())로 파일 없는 가짜 DB를 만든다.
"""
from functools import lru_cache
from pathlib import Path

from core.config import get_settings
from core.store.crypto import TokenBox
from core.store.sqlite import SqliteStore
from core.store.store import Member, Session, Store

DEFAULT_FILE = Path(__file__).resolve().parents[2] / "data" / "app.sqlite3"


def database_file(url: str) -> str:
    """DATABASE_URL을 SQLite 파일 경로로 바꾼다. 비어 있으면 backend/data/app.sqlite3."""
    if not url:
        return str(DEFAULT_FILE)
    if url.startswith("sqlite:///"):
        return url.removeprefix("sqlite:///")
    raise ValueError("DATABASE_URL은 지금 sqlite:///경로 형식만 지원합니다.")


@lru_cache(maxsize=1)
def get_store() -> Store:
    settings = get_settings()
    return SqliteStore(database_file(settings.database_url), TokenBox(settings.token_encryption_key))


__all__ = ["Member", "Session", "SqliteStore", "Store", "TokenBox", "database_file", "get_store"]
