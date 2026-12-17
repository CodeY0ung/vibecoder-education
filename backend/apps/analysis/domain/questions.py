"""면접 질문과 면접 항목의 형식과 규칙. 4번 면접 담당 파일이다. 기준은 docs/specs/api.md."""
import re
import zlib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from apps.analysis.domain.evidence import Evidence

MAX_QUESTIONS = 15  # 지도 전체의 질문 수 (FR-10)
INTERVIEW_ITEMS = 6  # 면접관 모드에서 묻는 질문 수
MAX_KEYWORDS = 5
# 질문 난이도: 1 기본(무엇을 어떻게), 2 심화(왜 이렇게, 다른 방법), 3 압박(실패, 동시성, 규모, 보안, 한계)
LEVELS = (1, 2, 3)
DEFAULT_LEVEL = 2
LEVEL_NAMES = {1: "기본", 2: "심화", 3: "압박"}


@dataclass(frozen=True)
class Question:
    id: str
    q: str
    weak: str  # 흔히 나오는 얕은 답변
    strong: str  # 현업자가 납득하는 답변
    follow_up: str | None = None
    evidence: tuple[Evidence, ...] | None = None
    inferred: bool = True  # 근거가 확인되지 않은 답변은 추정이다
    level: int = DEFAULT_LEVEL  # LEVELS 중 하나


@dataclass(frozen=True)
class Point:
    """면접 답변에서 짚어야 하는 핵심."""

    label: str
    why: str
    follow: str  # 빠졌을 때의 꼬리 질문
    keywords: tuple[str, ...]  # 판정 요청이 실패했을 때 화면이 쓰는 낱말


@dataclass(frozen=True)
class InterviewItem:
    question_id: str
    path: tuple[str, ...]  # 질문이 있는 노드까지의 id (root 제외)
    points: tuple[Point, ...]


def question_share(features: int) -> int:
    """기능 하나에 두는 질문 수. 남는 질문은 전체(root)에 둔다."""
    return {1: 6, 2: 5, 3: 4, 4: 3}.get(features, 2)


def level(value: object) -> int:
    """모델이 적은 난이도. 모양이 다르면 심화로 둔다."""
    return value if isinstance(value, int) and value in LEVELS else DEFAULT_LEVEL


def wanted_levels(node: str, picks: int) -> tuple[int, ...]:
    """면접 항목으로 쓸 질문의 난이도. 기능마다 시작하는 난이도를 달리 해 전체 6개에 기본·심화·압박이 고루 섞이게 한다."""
    start = zlib.crc32(node.encode()) % len(LEVELS)
    return tuple(LEVELS[(start + i) % len(LEVELS)] for i in range(picks))


def mix_levels(
    ready: list[tuple["Question", "InterviewItem"]], wanted: tuple[int, ...]
) -> list[tuple["Question", "InterviewItem"]]:
    """(질문, 항목) 목록을 wanted 순서의 난이도대로 고르고, 모자라면 남은 것으로 채운다."""
    left = list(ready)
    out: list[tuple[Question, InterviewItem]] = []
    for level in wanted:
        found = next((pair for pair in left if pair[0].level == level), None)
        if found is not None:
            left.remove(found)
            out.append(found)
    return out + left


def keywords(words: Iterable[str]) -> tuple[str, ...]:
    """소문자, 공백 없음, 겹치지 않게."""
    cleaned = (re.sub(r"\s+", "", word).lower() for word in words)
    return tuple(dict.fromkeys(word for word in cleaned if len(word) >= 2))[:MAX_KEYWORDS]


def same_question(text: str) -> str:
    """겹치는 질문을 찾을 때 견주는 모양."""
    return re.sub(r"[\W_]+", "", text).lower()


def interview_violations(questions: Mapping[str, tuple[str, ...]], interview: Sequence[InterviewItem]) -> list[str]:
    """면접 항목 조건 중 어긴 것. questions는 질문 id → 질문이 있는 노드까지의 id."""
    found: list[str] = []
    if len(interview) != INTERVIEW_ITEMS:
        found.append(f"면접 항목이 {INTERVIEW_ITEMS}개가 아님")
    for item in interview:
        tidy = all(p.keywords and all(k == re.sub(r"\s+", "", k).lower() for k in p.keywords) for p in item.points)
        if questions.get(item.question_id) != item.path or not 2 <= len(item.points) <= 3 or not tidy:
            found.append(f"면접 항목 {item.question_id}: 질문 위치, 핵심 수, 낱말 중 맞지 않는 것이 있음")
    return found
