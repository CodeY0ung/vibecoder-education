"""로그인 저장 창구. 박소연 담당.

로그인 코드(core/auth.py)는 회원, 세션, GitHub 토큰을 이 창구로만 저장하고 꺼낸다.
DB 종류(지금은 SQLite)는 창구 뒤에 숨겨, 나중에 PostgreSQL로 바꿔도 로그인 코드는 그대로 둔다.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Member:
    id: str  # "github:12345"처럼 제공사와 제공사의 사용자 번호
    name: str
    created_at: float


@dataclass(frozen=True)
class Session:
    member_id: str
    provider: str
    expires_at: float
    repo_access: bool = False  # 이 로그인에서 GitHub repo 권한을 받았는지


class Store(ABC):
    # 회원
    @abstractmethod
    def find_or_create_member(self, provider: str, provider_id: str, name: str) -> Member:
        """처음이면 가입시키고, 이미 있으면 있는 회원을 돌려준다. 같은 사람이 두 번 생기지 않는다."""

    @abstractmethod
    def get_member(self, member_id: str) -> Member | None: ...

    @abstractmethod
    def delete_member(self, member_id: str) -> None:
        """탈퇴. 회원, 세션, 토큰을 모두 지운다."""

    # 세션: 세션 번호는 그대로 두지 않고 해시로만 저장한다
    @abstractmethod
    def save_session(
        self, session_id: str, member_id: str, provider: str, expires_at: float, repo_access: bool = False
    ) -> None:
        """회원을 먼저 만든 뒤에 부른다."""

    @abstractmethod
    def read_session(self, session_id: str) -> Session | None:
        """없거나 만료됐으면 None."""

    @abstractmethod
    def delete_session(self, session_id: str) -> None:
        """로그아웃."""

    @abstractmethod
    def delete_member_sessions(self, member_id: str) -> None:
        """모든 기기에서 로그아웃."""

    @abstractmethod
    def delete_expired_sessions(self, now: float) -> int:
        """만료된 세션을 지우고 지운 개수를 돌려준다."""

    # GitHub 토큰: 회원마다 하나, 암호화해서 저장한다.
    # 세션을 지워 그 회원의 살아 있는 세션이 하나도 없으면 토큰도 지운다(backend.md B2, 2026-12-15).
    @abstractmethod
    def save_github_token(self, member_id: str, token: str, repo_access: bool = False) -> None:
        """repo 권한이 있는 토큰은 나중에 받은 권한 없는 토큰으로 덮어쓰지 않는다."""

    @abstractmethod
    def read_github_token(self, member_id: str) -> str | None: ...

    @abstractmethod
    def github_repo_access(self, member_id: str) -> bool:
        """저장된 토큰에 repo 권한이 있는지. 토큰이 없으면 False."""

    @abstractmethod
    def delete_github_token(self, member_id: str) -> None: ...
