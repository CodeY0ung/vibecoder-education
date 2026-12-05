"""로그인 정보의 공통 접점. 형식은 docs/specs/api.md."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class CurrentUser:
    id: str
    github_token: str | None = field(default=None, repr=False)


def get_current_user() -> CurrentUser | None:
    """로그인 구현 전이라 항상 None."""
    return None