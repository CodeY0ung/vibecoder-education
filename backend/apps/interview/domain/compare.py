"""면접 준비 [선택 이유]의 다른 방법 비교. 형식은 docs/specs/api-interview.md의 CompareResponse.

다른 방법마다 '왜 내가 고른 방법이 나은가'와 '이 방법이 더 나을 때'를 쓴다.
내 코드를 본 것이 아니라 일반 기술 지식으로 쓰므로, 보낸 글에 없는 숫자가 생기면 받지 않는다.
"""
import re
from dataclasses import dataclass
from typing import Any

from apps.interview.domain.evaluation import TooLarge

MAX_ALTERNATIVES = 5
MAX_INPUT_CHARS = 3_000
MAX_TEXT_CHARS = 300  # 비교 글 한 칸
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


class Rejected(ValueError):
    """형식은 맞지만 보낸 글에 없는 숫자가 생겨 쓰지 않는 비교."""


@dataclass(frozen=True)
class Card:
    """[선택 이유] 카드 하나. 분석 결과의 설명만 받고 코드는 받지 않는다."""

    name: str
    summary: str
    choice: str
    reason: str  # 고른 이유(분석 결과의 pitch)
    alternatives: tuple[str, ...]  # 화면에서 나눈 다른 방법
    limit: str

    def chars(self) -> int:
        return sum(map(len, (self.name, self.summary, self.choice, self.reason, self.limit, *self.alternatives)))


@dataclass(frozen=True)
class Comparison:
    alternative: str  # 보낸 다른 방법 그대로
    why_mine: str  # 이 방법보다 내가 고른 방법이 나은 이유
    when_better: str  # 이 방법이 더 나을 때


def check_size(card: Card) -> None:
    if not card.alternatives:
        raise ValueError("다른 방법이 없습니다.")
    if len(card.alternatives) > MAX_ALTERNATIVES:
        raise TooLarge(f"다른 방법은 {MAX_ALTERNATIVES}개까지 비교할 수 있습니다.")
    if card.chars() > MAX_INPUT_CHARS:
        raise TooLarge("보낸 설명이 너무 깁니다.")


def comparisons(raw: dict[str, Any], card: Card) -> tuple[Comparison, ...]:
    """모델이 쓴 비교를 보낸 순서대로 받는다. 개수가 다르거나 칸이 비면 ValueError, 새 숫자나 너무 긴 글은 Rejected."""
    items = raw["items"]
    if len(items) != len(card.alternatives):
        raise ValueError("다른 방법 개수와 비교 개수가 다름")
    known = set(_NUMBER.findall(" ".join((card.name, card.summary, card.choice, card.reason, card.limit, *card.alternatives))))
    out = []
    for alternative, item in zip(card.alternatives, items):
        why_mine, when_better = item["whyMine"].strip(), item["whenBetter"].strip()
        if not why_mine or not when_better:
            raise ValueError("비교 칸이 비어 있음")
        if max(len(why_mine), len(when_better)) > MAX_TEXT_CHARS:
            raise Rejected("너무 긺")
        if set(_NUMBER.findall(why_mine + " " + when_better)) - known:
            raise Rejected("보낸 글에 없는 숫자가 생김")
        out.append(Comparison(alternative, why_mine, when_better))
    return tuple(out)
