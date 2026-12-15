"""채점 기준이 없는 면접 질문에 '꼭 짚을 핵심'을 만든다. 형식은 docs/specs/api-interview.md의 PointsResponse.

분석 결과의 질문(납득되는 답변, 얕은 답변, 근거 코드)만 받아 핵심 2~3개와 그 이유, 빠졌을 때의 꼬리 질문을 쓴다.
"""
import re
from dataclasses import dataclass
from typing import Any

from apps.interview.domain.evaluation import TooLarge

MIN_POINTS, MAX_POINTS = 2, 3
MAX_INPUT_CHARS = 12_000
MAX_LABEL_CHARS = 40
MAX_TEXT_CHARS = 200
MAX_KEYWORDS = 5


@dataclass(frozen=True)
class Source:
    path: str
    start_line: int
    source: str


@dataclass(frozen=True)
class Asked:
    """분석 결과의 질문 하나."""

    question: str
    strong: str  # 현업자가 납득하는 답변
    weak: str  # 흔히 나오는 얕은 답변
    follow_up: str
    sources: tuple[Source, ...]

    def chars(self) -> int:
        return sum(map(len, (self.question, self.strong, self.weak, self.follow_up))) + sum(len(s.source) for s in self.sources)


@dataclass(frozen=True)
class MadePoint:
    label: str  # 짚어야 하는 핵심
    why: str  # 왜 필요한지
    follow: str  # 빠졌을 때의 꼬리 질문
    keywords: tuple[str, ...]  # 판정 요청이 실패했을 때 화면이 쓰는 낱말


def check_size(asked: Asked) -> None:
    if not asked.question.strip() or not asked.strong.strip():
        raise ValueError("질문과 납득되는 답변이 있어야 합니다.")
    if asked.chars() > MAX_INPUT_CHARS:
        raise TooLarge("보낸 질문과 코드가 너무 깁니다.")


def keywords(words: Any) -> tuple[str, ...]:
    """소문자, 공백 없음, 두 글자 이상, 겹치지 않게."""
    cleaned = (re.sub(r"\s+", "", str(word)).lower() for word in words or ())
    return tuple(dict.fromkeys(word for word in cleaned if len(word) >= 2))[:MAX_KEYWORDS]


def points(raw: dict[str, Any]) -> tuple[MadePoint, ...]:
    """모델이 쓴 핵심을 받는다. 개수가 맞지 않거나 칸이 비었거나 너무 길면 ValueError."""
    items = raw["points"]
    if not MIN_POINTS <= len(items) <= MAX_POINTS:
        raise ValueError("핵심은 2~3개여야 함")
    out = []
    for item in items:
        label, why, follow = (str(item[key]).strip() for key in ("label", "why", "follow"))
        if not label or not why or not follow:
            raise ValueError("핵심 칸이 비어 있음")
        if len(label) > MAX_LABEL_CHARS or max(len(why), len(follow)) > MAX_TEXT_CHARS:
            raise ValueError("핵심 글이 너무 긺")
        out.append(MadePoint(label, why, follow, keywords(item.get("keywords"))))
    if len({p.label for p in out}) != len(out):
        raise ValueError("같은 핵심이 겹침")
    return tuple(out)
