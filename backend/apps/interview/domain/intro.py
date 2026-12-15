"""면접 준비의 1분·3분 소개. 형식은 docs/specs/api-interview.md의 IntroResponse.

1분 소개가 3분 소개의 앞부분이 되도록, 모델은 1분 소개와 3분 소개의 뒷부분을 따로 쓰고 코드가 잇는다.
"""
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from apps.interview.domain.evaluation import TooLarge

MAX_FEATURES = 10
MAX_ROLE_CHARS = 300
MAX_INPUT_CHARS = 12_000  # 보낸 설명 전체
MAX_CONFIRM = 8


@dataclass(frozen=True)
class Why:
    choice: str
    alternative: str
    limit: str


@dataclass(frozen=True)
class Part:
    """분석 결과의 프로젝트 전체나 기능 하나. 코드는 받지 않고 설명만 받는다."""

    name: str
    tech: str
    summary: str
    pitch: str = ""
    why: Why | None = None

    def chars(self) -> int:
        why = self.why
        return sum(map(len, (self.name, self.tech, self.summary, self.pitch))) + (
            len(why.choice) + len(why.alternative) + len(why.limit) if why else 0
        )


@dataclass(frozen=True)
class Intro:
    one_minute: str
    three_minute: str  # 1분 소개로 시작한다
    to_confirm: tuple[str, ...]  # 근거가 없어 사용자가 직접 채워야 하는 부분


def check_size(project: Part, features: Sequence[Part], role: str) -> None:
    if len(features) > MAX_FEATURES:
        raise TooLarge("기능이 너무 많습니다.")
    if len(role) > MAX_ROLE_CHARS:
        raise TooLarge(f"역할은 {MAX_ROLE_CHARS}자까지 적을 수 있습니다.")
    if project.chars() + sum(f.chars() for f in features) + len(role) > MAX_INPUT_CHARS:
        raise TooLarge("보낸 설명이 너무 깁니다.")


def intro(raw: dict[str, Any]) -> Intro:
    """모델의 결과를 받아 3분 소개를 잇는다. 형식이 다르거나 비어 있으면 ValueError."""
    one, rest = raw["oneMinute"].strip(), raw["rest"].strip()
    if not one or not rest:
        raise ValueError("소개가 비어 있음")
    confirm = tuple(dict.fromkeys(c.strip() for c in raw["toConfirm"] if c.strip()))[:MAX_CONFIRM]
    return Intro(one, f"{one}\n\n{rest}", confirm)
