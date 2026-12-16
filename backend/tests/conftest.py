import pytest
from cryptography.fernet import Fernet

from core import auth, metrics
from core.store import SqliteStore, TokenBox


@pytest.fixture(autouse=True)
def metrics_file(tmp_path):
    """사용 지표를 테스트마다 빈 임시 파일에 쓴다."""
    metrics.use(tmp_path / "metrics.sqlite3")
    yield
    metrics.use(None)


@pytest.fixture(autouse=True)
def login_store():
    """회원과 세션을 테스트마다 빈 메모리 DB에 둔다. 실제 DB 파일은 건드리지 않는다."""
    auth.use(SqliteStore(":memory:", TokenBox(Fernet.generate_key().decode())))
    yield
    auth.use(None)
