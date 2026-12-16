"""로그인 저장 창구의 SQLite 구현. 파일 경로 대신 ":memory:"를 주면 테스트용 가짜 DB가 된다."""
import hashlib
import os
import sqlite3
import time
from collections.abc import Callable
from pathlib import Path
from threading import Lock

from core.store.crypto import TokenBox
from core.store.store import Member, Session, Store

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS members (id TEXT PRIMARY KEY, provider TEXT NOT NULL, provider_id TEXT NOT NULL,"
    " name TEXT NOT NULL, created_at REAL NOT NULL, UNIQUE (provider, provider_id))",
    "CREATE TABLE IF NOT EXISTS sessions (id_hash TEXT PRIMARY KEY,"
    " member_id TEXT NOT NULL REFERENCES members (id) ON DELETE CASCADE,"
    " provider TEXT NOT NULL, expires_at REAL NOT NULL, repo_access INTEGER NOT NULL)",
    "CREATE INDEX IF NOT EXISTS sessions_member ON sessions (member_id)",
    "CREATE TABLE IF NOT EXISTS github_tokens (member_id TEXT PRIMARY KEY REFERENCES members (id) ON DELETE CASCADE,"
    " token BLOB NOT NULL, repo_access INTEGER NOT NULL, saved_at REAL NOT NULL)",
)


def _hash(session_id: str) -> str:
    return hashlib.sha256(session_id.encode()).hexdigest()


def _owner_only(path: Path) -> None:
    """DB 파일은 소유자만 읽고 쓴다(0600). Windows에서는 읽기 전용 여부만 바뀐다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        os.close(os.open(path, os.O_CREAT | os.O_WRONLY, 0o600))
    os.chmod(path, 0o600)


class SqliteStore(Store):
    def __init__(self, file: str, box: TokenBox, clock: Callable[[], float] = time.time) -> None:
        if file != ":memory:":
            _owner_only(Path(file))
        self._box, self._clock, self._lock = box, clock, Lock()
        # FastAPI가 보통 함수를 여러 스레드에서 부르므로 연결 하나를 잠금으로 나눠 쓴다
        self._db = sqlite3.connect(file, timeout=5, check_same_thread=False, isolation_level=None)
        self._db.execute("PRAGMA foreign_keys = ON")
        with self._lock:
            for statement in _SCHEMA:
                self._db.execute(statement)

    def _run(self, sql: str, *args: object) -> sqlite3.Cursor:
        return self._db.execute(sql, args)

    # 회원
    def find_or_create_member(self, provider: str, provider_id: str, name: str) -> Member:
        member_id = f"{provider}:{provider_id}"
        with self._lock:
            self._run(
                "INSERT OR IGNORE INTO members VALUES (?, ?, ?, ?, ?)", member_id, provider, provider_id, name, self._clock()
            )
            row = self._run("SELECT id, name, created_at FROM members WHERE id = ?", member_id).fetchone()
        return Member(*row)

    def get_member(self, member_id: str) -> Member | None:
        with self._lock:
            row = self._run("SELECT id, name, created_at FROM members WHERE id = ?", member_id).fetchone()
        return Member(*row) if row else None

    def delete_member(self, member_id: str) -> None:
        with self._lock:
            self._run("BEGIN")
            self._run("DELETE FROM github_tokens WHERE member_id = ?", member_id)
            self._run("DELETE FROM sessions WHERE member_id = ?", member_id)
            self._run("DELETE FROM members WHERE id = ?", member_id)
            self._run("COMMIT")

    # 세션
    def save_session(
        self, session_id: str, member_id: str, provider: str, expires_at: float, repo_access: bool = False
    ) -> None:
        with self._lock:
            self._run(
                "INSERT OR REPLACE INTO sessions VALUES (?, ?, ?, ?, ?)",
                _hash(session_id), member_id, provider, expires_at, int(repo_access),
            )

    def read_session(self, session_id: str) -> Session | None:
        with self._lock:
            row = self._run(
                "SELECT member_id, provider, expires_at, repo_access FROM sessions WHERE id_hash = ?", _hash(session_id)
            ).fetchone()
        if row is None or row[2] <= self._clock():
            return None
        return Session(row[0], row[1], row[2], bool(row[3]))

    def delete_session(self, session_id: str) -> None:
        with self._lock:
            row = self._run("SELECT member_id FROM sessions WHERE id_hash = ?", _hash(session_id)).fetchone()
            self._run("DELETE FROM sessions WHERE id_hash = ?", _hash(session_id))
            if row:
                self._drop_token_without_session(row[0], self._clock())

    def delete_member_sessions(self, member_id: str) -> None:
        with self._lock:
            self._run("DELETE FROM sessions WHERE member_id = ?", member_id)
            self._drop_token_without_session(member_id, self._clock())

    def delete_expired_sessions(self, now: float) -> int:
        with self._lock:
            members = [row[0] for row in self._run("SELECT DISTINCT member_id FROM sessions WHERE expires_at <= ?", now)]
            removed = self._run("DELETE FROM sessions WHERE expires_at <= ?", now).rowcount
            for member_id in members:
                self._drop_token_without_session(member_id, now)
        return removed

    def _drop_token_without_session(self, member_id: str, now: float) -> None:
        self._run(
            "DELETE FROM github_tokens WHERE member_id = ?"
            " AND NOT EXISTS (SELECT 1 FROM sessions WHERE member_id = ? AND expires_at > ?)",
            member_id, member_id, now,
        )

    # GitHub 토큰
    def save_github_token(self, member_id: str, token: str, repo_access: bool = False) -> None:
        with self._lock:
            row = self._run("SELECT repo_access FROM github_tokens WHERE member_id = ?", member_id).fetchone()
            if row and row[0] and not repo_access:
                return  # 일반 로그인 토큰에는 repo 권한이 없어, 덮어쓰면 비공개 저장소 연결이 끊긴다
            self._run(
                "INSERT OR REPLACE INTO github_tokens VALUES (?, ?, ?, ?)",
                member_id, self._box.seal(token), int(repo_access), self._clock(),
            )

    def read_github_token(self, member_id: str) -> str | None:
        with self._lock:
            row = self._run("SELECT token FROM github_tokens WHERE member_id = ?", member_id).fetchone()
        return self._box.unseal(row[0]) if row else None

    def github_repo_access(self, member_id: str) -> bool:
        with self._lock:
            row = self._run("SELECT repo_access FROM github_tokens WHERE member_id = ?", member_id).fetchone()
        return bool(row and row[0])

    def delete_github_token(self, member_id: str) -> None:
        with self._lock:
            self._run("DELETE FROM github_tokens WHERE member_id = ?", member_id)
