"""사용 지표의 공통 접점. 숫자와 짧은 코드만 SQLite 파일에 남긴다.

계정, 저장소 이름과 경로, 코드, 질문과 답변 원문, IP는 저장하지 않는다. 그래서 값은 숫자, 참/거짓,
짧은 코드 문자열만 받는다. 기록에 실패해도 서비스는 계속 돌아야 하므로 record는 예외를 내지 않는다.
"""
import json
import logging
import re
import sqlite3
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Lock

from core.config import get_settings

logger = logging.getLogger(__name__)

EVENT_DAYS = 90  # 원시 이벤트 보관 기간
AUDIT_DAYS = 365
_CODE = re.compile(r"[A-Za-z0-9_.:\-]{1,40}")  # 문장이 아니라 코드만 통과한다
_NAME = re.compile(r"[a-z][a-z0-9_]{0,39}")
_MAX_PROPS = 12

_lock = Lock()
_path: Path | None = None
_swept_day = ""


def use(path: Path | None) -> None:
    """저장 파일을 바꾼다. 테스트에서 쓴다."""
    global _path, _swept_day
    _path, _swept_day = path, ""


def _file() -> Path:
    if _path is not None:
        return _path
    configured = get_settings().metrics_db
    return Path(configured) if configured else Path(__file__).resolve().parents[1] / "data" / "metrics.sqlite3"


def _connect() -> sqlite3.Connection:
    path = _file()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=5)
    connection.execute("CREATE TABLE IF NOT EXISTS events (day TEXT, at REAL, kind TEXT, props TEXT)")
    connection.execute("CREATE INDEX IF NOT EXISTS events_day ON events (day)")
    connection.execute("CREATE TABLE IF NOT EXISTS audits (day TEXT, at REAL, actor TEXT, action TEXT)")
    return connection


def _day(offset: int = 0) -> str:
    return (datetime.now(UTC) - timedelta(days=offset)).strftime("%Y-%m-%d")


def clean(props: dict[str, object]) -> dict[str, object]:
    """저장해도 되는 값만 남긴다."""
    kept: dict[str, object] = {}
    for key, value in props.items():
        if len(kept) == _MAX_PROPS or not _NAME.fullmatch(key):
            continue
        if isinstance(value, bool) or (isinstance(value, int) and abs(value) < 10**12):
            kept[key] = value
        elif isinstance(value, float) and abs(value) < 10**12:
            kept[key] = round(value, 2)
        elif isinstance(value, str) and _CODE.fullmatch(value):
            kept[key] = value
    return kept


def _sweep(connection: sqlite3.Connection) -> None:
    global _swept_day
    today = _day()
    if _swept_day != today:  # 하루에 한 번 보관 기간이 지난 것을 지운다
        connection.execute("DELETE FROM events WHERE day < ?", (_day(EVENT_DAYS),))
        connection.execute("DELETE FROM audits WHERE day < ?", (_day(AUDIT_DAYS),))
        _swept_day = today


def record(kind: str, **props: object) -> None:
    if not _NAME.fullmatch(kind):
        return
    try:
        with _lock, _connect() as connection:
            _sweep(connection)
            connection.execute(
                "INSERT INTO events VALUES (?, ?, ?, ?)", (_day(), time.time(), kind, json.dumps(clean(props)))
            )
    except (sqlite3.Error, OSError) as error:
        logger.warning("metrics record failed error=%s", type(error).__name__)


def events(days: int) -> list[tuple[str, str, dict[str, object]]]:
    """최근 days일의 (날짜, 종류, 값)."""
    with _lock, _connect() as connection:
        rows = connection.execute(
            "SELECT day, kind, props FROM events WHERE day >= ? ORDER BY at", (_day(max(days, 1) - 1),)
        ).fetchall()
    return [(day, kind, json.loads(props)) for day, kind, props in rows]


def audit(actor: str, action: str) -> None:
    """관리자가 한 일을 남긴다."""
    try:
        with _lock, _connect() as connection:
            connection.execute("INSERT INTO audits VALUES (?, ?, ?, ?)", (_day(), time.time(), actor, action))
    except (sqlite3.Error, OSError) as error:
        logger.warning("metrics audit failed error=%s", type(error).__name__)


def audits(limit: int = 100) -> list[tuple[float, str, str]]:
    with _lock, _connect() as connection:
        return connection.execute("SELECT at, actor, action FROM audits ORDER BY at DESC LIMIT ?", (limit,)).fetchall()
