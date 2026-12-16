"""모의 면접 답변 판정의 형식과, 코드로 정하는 규칙. 형식은 docs/specs/api.md의 EvaluateResponse."""
import re
from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

Verdict = Literal["used", "mentioned", "notUsed"]

MAX_POINTS = 5
MAX_QUESTION_CHARS = 500
MAX_ANSWER_CHARS = 4_000
MAX_SOURCES = 20
MAX_SOURCE_CHARS = 40_000
REQUESTS_PER_WINDOW = 60  # 같은 주소에서 10분 동안
WINDOW_SECONDS = 600.0


class EvaluationError(Exception):
    """메시지는 사용자에게 그대로 보여 주는 문장이다."""


class TooLarge(EvaluationError):
    pass


class RateLimited(EvaluationError):
    pass


class JudgeFailed(EvaluationError):
    pass


@dataclass(frozen=True)
class Point:
    label: str
    why: str


@dataclass(frozen=True)
class Source:
    path: str
    start_line: int
    source: str

    @property
    def end_line(self) -> int:
        return self.start_line + self.source.count("\n")


@dataclass(frozen=True)
class Evidence:
    path: str
    start_line: int
    end_line: int


@dataclass(frozen=True)
class Result:
    verdict: Verdict
    hit: bool
    quote: str | None
    reason: str
    evidence: tuple[Evidence, ...]


@dataclass(frozen=True)
class Evaluation:
    results: tuple[Result, ...]
    follow_up: str | None


def check_size(question: str, points: Sequence[Point], answer: str, sources: Sequence[Source]) -> None:
    if not points or len(points) > MAX_POINTS or len(sources) > MAX_SOURCES:
        raise TooLarge("판정할 핵심이나 코드의 수가 맞지 않습니다.")
    if len(question) > MAX_QUESTION_CHARS or len(answer) > MAX_ANSWER_CHARS:
        raise TooLarge("답변이 너무 깁니다. 줄여서 다시 시도해 주세요.")
    if sum(len(source.source) for source in sources) > MAX_SOURCE_CHARS:
        raise TooLarge("함께 보낸 코드가 너무 큽니다.")


def _flat(text: str) -> str:
    return re.sub(r"\s+", "", text).lower()


def quoted(answer: str, quote: str) -> bool:
    """인용문이 답변에 실제로 있는지. 띄어쓰기와 대소문자 차이는 넘어간다."""
    wanted = _flat(quote)
    return len(wanted) >= 2 and wanted in _flat(answer)


# 하지 않았다, 모른다고 말하는 표현. '않도록', '않으면'처럼 목적이나 조건을 말하는 것은 뺀다
_NEGATION = re.compile(
    r"(?<![가-힣])(안|못)\s*(썼|쓰|씀|했|하|함|넣|붙|걸|만들|둠|뒀|두|챙|막)"
    r"|지\s*(않|못)(?!\s*(도록|게|으려|으면|기\s*위해|기\s*때문))"
    r"|모르겠|모릅|몰라|몰랐|잘\s*모르"
    r"|필요\s*(가|는|도)?\s*없"
    r"|\b(didn't|did\s+not|don't|do\s+not|never|not\s+use[d]?)\b",
    re.IGNORECASE,
)
# 한 문장 안에서 앞뒤 말을 나누는 곳 ('A는 안 썼지만 B는 했습니다')
# '~다고 생각했다'처럼 말을 옮기는 '고'에서는 나누지 않는다
_CLAUSE = re.compile(r"지만|는데|그리고|하지만|그런데|(?<=[가-힣])(?<![다라])고\s|[.,!?;\n]|\bbut\b", re.IGNORECASE)

NOT_FOUND_REASON = "AI가 근거로 든 문장이 답변에서 확인되지 않아 짚은 것으로 보지 않았습니다."
NEGATED_REASON = "답변에서 이 부분은 하지 않았거나 모른다고 말해서 짚은 것으로 보지 않았습니다."


def negated(quote: str, label: str = "") -> bool:
    """인용문이 그 핵심을 하지 않았다거나 모른다고 말하면 True.

    핵심의 낱말이 나오는 마디만 보고, 그 마디가 모두 부정이어야 True다
    ('A는 안 썼지만 B는 했습니다'에서 B는 짚은 것이다).
    핵심의 낱말이 나오지 않으면 모델의 판정을 따른다. '항목마다 따로 조회하지 않습니다'처럼
    다른 말로 핵심을 설명하는 문장에도 부정 표현이 들어가기 때문이다.
    """
    clauses = [part for part in _CLAUSE.split(quote) if part and part.strip()]
    words = [_flat(word) for word in label.split() if len(_flat(word)) >= 2]

    def about(part: str) -> bool:
        flat = _flat(part)  # 'retry'와 'retries'처럼 끝만 다른 말도 같은 낱말로 본다
        return any(word in flat or (len(word) >= 4 and word[:-1] in flat) for word in words)

    checked = [part for part in clauses if about(part)]
    return bool(checked) and all(_NEGATION.search(part) for part in checked)


def evaluation(raw: dict[str, Any], points: Sequence[Point], answer: str, sources: Sequence[Source]) -> Evaluation:
    """모델의 판정을 받아 인용문, 근거 줄, 맞힘 여부를 코드로 정한다. 형식이 다르면 ValueError."""
    judged = raw["results"]
    if len(judged) != len(points):
        raise ValueError("판정 수가 핵심 수와 다름")
    results = []
    for point, item in zip(points, judged):
        verdict = item["verdict"]
        if verdict not in ("used", "mentioned", "notUsed"):
            raise ValueError("verdict 값이 다름")
        quote = item["quote"].strip()
        found = quoted(answer, quote)
        reason = item["reason"].strip()
        # 코드가 판정을 바꾸면 화면에 보이는 이유도 그 까닭으로 바꾼다
        if verdict == "used" and found and negated(quote, point.label):
            verdict, reason = "notUsed", NEGATED_REASON
        elif verdict == "used" and not found:
            reason = NOT_FOUND_REASON
        evidence = []
        for cited in item["evidence"]:
            index = cited["source"]
            if 0 <= index < len(sources):
                source = sources[index]
                if source.start_line <= cited["from"] <= cited["to"] <= source.end_line:
                    evidence.append(Evidence(source.path, cited["from"], cited["to"]))
        results.append(Result(
            verdict=verdict, hit=verdict == "used" and found, quote=quote if found else None,
            reason=reason, evidence=tuple(evidence),
        ))
    # 꼬리 질문이 없으면 화면이 빠진 핵심의 준비된 꼬리 질문을 쓴다.
    target = raw.get("followUpPoint")
    # 빠진 핵심이 있으면 그것을 묻는다. 모두 짚었으면 방법 없이 했다고만 말한 핵심을 더 물을 수 있다
    all_hit = all(r.hit for r in results)
    aimed = isinstance(target, int) and 1 <= target <= len(results) and (all_hit or not results[target - 1].hit)
    follow_up = raw["followUp"].strip() if aimed else ""
    return Evaluation(tuple(results), follow_up or None)


class RateLimit:
    """LLM 비용이 새지 않게 주소마다 최근 요청 수를 센다."""

    def __init__(self, limit: int = REQUESTS_PER_WINDOW, seconds: float = WINDOW_SECONDS) -> None:
        self._limit, self._seconds = limit, seconds
        self._seen: deque[tuple[float, str]] = deque()

    def take(self, client: str, now: float) -> None:
        while self._seen and now - self._seen[0][0] >= self._seconds:
            self._seen.popleft()
        if sum(1 for _, who in self._seen if who == client) >= self._limit:
            raise RateLimited("요청이 많습니다. 잠시 후 다시 시도해 주세요.")
        self._seen.append((now, client))
