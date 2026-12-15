"""면접 준비의 1분·3분 소개. 형식은 docs/specs/api-interview.md의 IntroResponse.

1분 소개가 3분 소개의 앞부분이 되도록, 모델은 1분 소개와 3분 소개의 뒷부분을 따로 쓰고 코드가 잇는다.
문장마다 왜 필요한지(purpose)와 어디서 왔는지(from)를 붙인다. 출처는 보낸 이름만 인정한다.
"""
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from apps.interview.domain.evaluation import TooLarge

MAX_FEATURES = 10
MAX_ROLE_CHARS = 300
MAX_STORY_CHARS = 1000  # 어려웠던 문제와 해결 과정
MAX_INPUT_CHARS = 12_000  # 보낸 설명 전체
MAX_CONFIRM = 8
MAX_LINES = 12  # 1분 소개, 뒷부분 각각
WHOLE = "전체"  # 모델이 프로젝트 전체를 출처로 적을 때 쓰는 이름
ROLE = "역할"  # 사용자가 적은 역할을 출처로 적을 때 쓰는 이름
STORY = "문제"  # 사용자가 적은 어려웠던 문제와 해결 과정을 출처로 적을 때 쓰는 이름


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
class Line:
    text: str
    purpose: str  # 면접에서 이 문장이 왜 필요한지
    sources: tuple[str, ...]  # 화면에 보일 출처. 예: 프로젝트 전체, 기능 "모임 참여", 내가 적은 역할
    traced: bool  # 모델이 적은 출처가 모두 보낸 자료에 있고 하나 이상인지


@dataclass(frozen=True)
class Intro:
    one_minute: tuple[Line, ...]
    three_minute: tuple[Line, ...]  # 1분 소개로 시작한다
    to_confirm: tuple[str, ...]  # 근거가 없어 사용자가 직접 채워야 하는 부분


def check_size(project: Part, features: Sequence[Part], role: str, story: str = "") -> None:
    if len(features) > MAX_FEATURES:
        raise TooLarge("기능이 너무 많습니다.")
    if len(role) > MAX_ROLE_CHARS:
        raise TooLarge(f"역할은 {MAX_ROLE_CHARS}자까지 적을 수 있습니다.")
    if len(story) > MAX_STORY_CHARS:
        raise TooLarge(f"문제와 해결 과정은 {MAX_STORY_CHARS}자까지 적을 수 있습니다.")
    if project.chars() + sum(f.chars() for f in features) + len(role) + len(story) > MAX_INPUT_CHARS:
        raise TooLarge("보낸 설명이 너무 깁니다.")


def _label(name: str, project: str) -> str:
    if name == WHOLE or name == project:
        return "프로젝트 전체"
    if name == ROLE:
        return "내가 적은 역할"
    return "내가 적은 문제·해결" if name == STORY else f'기능 "{name}"'


def _lines(raw: list[dict[str, Any]], known: set[str], project: str) -> tuple[Line, ...]:
    lines = []
    for item in raw[:MAX_LINES]:
        text = item["text"].strip()
        if not text:
            continue
        given = tuple(dict.fromkeys(s.strip() for s in item["from"] if s.strip()))
        kept = tuple(_label(s, project) for s in given if s in known)
        lines.append(Line(text, item["purpose"].strip(), kept, bool(given) and len(kept) == len(given)))
    if not lines:
        raise ValueError("소개가 비어 있음")
    return tuple(lines)


def intro(raw: dict[str, Any], project: Part, features: Sequence[Part]) -> Intro:
    """모델의 결과를 받아 3분 소개를 잇는다. 형식이 다르거나 비어 있으면 ValueError."""
    known = {WHOLE, ROLE, STORY, project.name, *(f.name for f in features)}
    one = _lines(raw["oneMinute"], known, project.name)
    rest = _lines(raw["rest"], known, project.name)
    confirm = tuple(dict.fromkeys(c.strip() for c in raw["toConfirm"] if c.strip()))[:MAX_CONFIRM]
    return Intro(one, one + rest, confirm)


# ── 내가 맡은 역할, 어려웠던 문제와 해결 과정 다듬기 ──

MAX_MISSING = 5
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


class Rejected(ValueError):
    """다듬은 글이 적은 내용을 벗어났다. 다시 시도한다."""


@dataclass(frozen=True)
class Polished:
    text: str
    missing: tuple[str, ...]  # 면접에서 물을 만한데 적지 않은 부분. 글에 지어 넣지 않고 따로 알린다


LIMITS = {"role": (MAX_ROLE_CHARS, "역할"), "story": (MAX_STORY_CHARS, "문제와 해결 과정")}


def check_note(field: str, text: str) -> None:
    limit, name = LIMITS[field]
    if len(text) > limit:
        raise TooLarge(f"{name}은 {limit}자까지 적을 수 있습니다.")


def polished(raw: dict[str, Any], original: str, field: str = "story") -> Polished:
    """모델이 다듬은 글을 받는다. 적지 않은 숫자가 생기거나 칸보다 길면 Rejected, 형식이 다르면 ValueError."""
    text = raw["text"].strip()
    if not text:
        raise ValueError("다듬은 글이 비어 있음")
    if len(text) > LIMITS[field][0]:
        raise Rejected("너무 긺")
    if set(_NUMBER.findall(text)) - set(_NUMBER.findall(original)):
        raise Rejected("적지 않은 숫자가 생김")
    missing = tuple(dict.fromkeys(m.strip() for m in raw["missing"] if m.strip()))[:MAX_MISSING]
    return Polished(text, missing)
