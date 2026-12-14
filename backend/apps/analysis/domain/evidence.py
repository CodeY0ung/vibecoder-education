"""설명의 근거. 기준은 docs/specs/api.md의 Evidence."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    """설명의 근거가 되는 저장소의 파일과 줄."""

    path: str
    start_line: int
    end_line: int
