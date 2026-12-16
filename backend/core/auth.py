"""로그인 정보의 공통 접점. 형식은 docs/specs/api.md.

회원, 세션, GitHub 토큰은 DB 창구(core/store, 박소연 담당)에 둔다. 쿠키에는 무작위 세션 번호만 담고,
DB에는 그 번호의 해시와 암호화한 토큰만 남는다. 토큰은 서버 밖으로 나가지 않는다.
"""
import secrets
import time
from dataclasses import dataclass, field

from fastapi import Request

from core import metrics
from core.config import get_settings
from core.store import Store, get_store

SESSION_COOKIE = "vibeon_session"
SESSION_SECONDS = 7 * 24 * 3600
ADMIN_SESSION_SECONDS = 12 * 3600  # 관리자 화면은 로그인한 지 오래되면 다시 로그인하게 한다


@dataclass(frozen=True)
class CurrentUser:
    id: str
    github_token: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Session:
    user_id: str
    name: str
    provider: str
    github_token: str | None = field(default=None, repr=False)
    expires_at: float = 0.0
    repo_access: bool = False  # 저장된 GitHub 토큰에 repo 권한이 있고 그 토큰을 읽을 수 있는지


_override: Store | None = None


def use(store: Store | None) -> None:
    """테스트에서 메모리 DB를 쓰게 한다. None이면 설정의 DB로 돌아간다."""
    global _override
    _override = store


def store() -> Store:
    return _override or get_store()


def open_session(user_id: str, name: str, provider: str, github_token: str | None, repo_access: bool = False) -> str:
    """처음이면 가입시키고 세션을 만든 뒤, 쿠키에 담을 번호를 돌려준다."""
    db, now = store(), time.time()
    db.delete_expired_sessions(now)
    member = db.find_or_create_member(provider, user_id.removeprefix(f"{provider}:"), name)
    if provider == "github" and github_token:  # Google·카카오 토큰은 보관하지 않는다
        db.save_github_token(member.id, github_token, repo_access)
    session_id = secrets.token_urlsafe(32)
    db.save_session(session_id, member.id, provider, now + SESSION_SECONDS, repo_access)
    return session_id


def read_session(session_id: str | None) -> Session | None:
    db = store()
    saved = db.read_session(session_id) if session_id else None
    member = db.get_member(saved.member_id) if saved else None
    if saved is None or member is None:
        return None
    token = db.read_github_token(member.id)
    # 암호화 키가 바뀌어 토큰을 못 읽으면 권한이 없는 것으로 본다(GitHub을 다시 연결하면 된다)
    repo_access = token is not None and db.github_repo_access(member.id)
    return Session(member.id, member.name, saved.provider, token, saved.expires_at, repo_access)


def close_session(session_id: str | None) -> None:
    """로그아웃. 그 회원의 살아 있는 세션이 더 없으면 GitHub 토큰도 지운다(창구가 처리)."""
    if session_id:
        store().delete_session(session_id)


def close_user_sessions(user_id: str) -> None:
    """탈퇴: 회원, 모든 세션, 토큰을 지운다."""
    store().delete_member(user_id)


def get_current_user(request: Request) -> CurrentUser | None:
    """FastAPI 의존성. 로그인하지 않았으면 None."""
    session = read_session(request.cookies.get(SESSION_COOKIE))
    return CurrentUser(session.user_id, session.github_token) if session else None


def is_admin(user_id: str) -> bool:
    """환경 변수 ADMIN_USERS나 관리자 화면에서 추가한 목록에 든 사용자인지."""
    listed = f"{get_settings().admin_users},{metrics.setting('admins') or ''}"
    return user_id in {name.strip() for name in listed.split(",") if name.strip()}


def is_owner(user_id: str) -> bool:
    """환경 변수에 적힌 관리자. 설정과 관리자 목록은 이 사람만 바꾼다."""
    return user_id in {name.strip() for name in get_settings().admin_users.split(",") if name.strip()}


def session_age(session_id: str | None) -> float | None:
    """로그인한 뒤 지난 시간(초). 세션이 없으면 None."""
    session = read_session(session_id)
    return None if session is None else time.time() - (session.expires_at - SESSION_SECONDS)
