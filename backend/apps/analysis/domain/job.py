import re
from dataclasses import dataclass
from typing import Literal

from apps.analysis.domain.errors import InvalidSource

Status = Literal["queued", "running", "done", "failed"]


@dataclass(frozen=True)
class Repository:
    owner: str
    name: str


@dataclass(frozen=True)
class Collection:
    """수집 결과. 파일 내용은 작업 폴더에 있고 여기에는 경로만 둔다."""

    files: tuple[str, ...]
    source_files: int


@dataclass
class Job:
    id: str
    source_name: str
    repository: Repository | None  # zip이면 None
    status: Status = "queued"
    step: int = 0
    error: str | None = None
    started_at: float | None = None
    finished_at: float | None = None
    collection: Collection | None = None


_REPOSITORY_URL = re.compile(r"https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?")


def parse_repository_url(url: str) -> Repository:
    match = _REPOSITORY_URL.fullmatch(url.strip())
    if not match or match.group(2) in {".", ".."}:
        raise InvalidSource("GitHub 저장소 주소 형식이 아닙니다. 예: https://github.com/owner/repo")
    return Repository(owner=match.group(1), name=match.group(2))
