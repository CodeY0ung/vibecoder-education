import time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ConfigDict, Field

from apps.interview.app.evaluate_service import EvaluateService
from apps.interview.app.intro_service import IntroService
from apps.interview.dependencies import get_evaluate_service, get_intro_service
from apps.interview.domain import compare as compared
from apps.interview.domain import evaluation as rules
from apps.interview.domain import intro as made
from apps.interview.domain import points as pointed
from core import consent, metrics
from core.auth import CurrentUser, get_current_user
from core.schema import ApiModel

# 형식은 docs/specs/api.md
router = APIRouter(prefix="/api/interview", tags=["interview"])

_STATUS = {rules.TooLarge: 413, rules.RateLimited: 429, rules.JudgeFailed: 502}


def signed_in(user: Annotated[CurrentUser | None, Depends(get_current_user)]) -> CurrentUser:
    """면접의 AI 기능은 LLM 비용이 들어 로그인한 사람만 쓴다. 손님은 모델을 부르기 전에 401로 돌려보낸다."""
    if user is None:
        raise HTTPException(status_code=401, detail="로그인한 뒤에 쓸 수 있습니다.")
    return user


SignedIn = Annotated[CurrentUser, Depends(signed_in)]


class PointSchema(ApiModel):
    label: str
    why: str


class SourceSchema(ApiModel):
    path: str
    start_line: int
    source: str


class EvaluateRequest(ApiModel):
    question: str
    points: list[PointSchema]
    answer: str
    sources: list[SourceSchema]
    store: bool = False  # 이 프로젝트의 질문과 답변을 보관해도 된다고 사용자가 골랐는지


class _Out(ApiModel):
    model_config = ConfigDict(from_attributes=True)


class EvidenceSchema(_Out):
    path: str
    start_line: int
    end_line: int


class ResultSchema(_Out):
    verdict: str
    hit: bool
    quote: str | None
    reason: str
    evidence: list[EvidenceSchema]


class EvaluateResponse(_Out):
    results: list[ResultSchema]
    follow_up: str | None


@router.post("/evaluate", response_model=EvaluateResponse)
async def evaluate(
    body: EvaluateRequest, request: Request, service: Annotated[EvaluateService, Depends(get_evaluate_service)],
    user: SignedIn,
) -> EvaluateResponse:
    started = time.monotonic()
    try:
        result = await service.evaluate(
            body.question,
            [rules.Point(p.label, p.why) for p in body.points],
            body.answer,
            [rules.Source(s.path, s.start_line, s.source) for s in body.sources],
            client=request.client.host if request.client else "unknown",
        )
    except rules.EvaluationError as error:
        metrics.record("evaluate", ok=False, reason=type(error).__name__)
        raise HTTPException(status_code=_STATUS[type(error)], detail=str(error))
    metrics.record(
        "evaluate", ok=True, ms=int((time.monotonic() - started) * 1000),
        points=len(result.results), hit=sum(1 for item in result.results if item.hit),
        # 모델이 "설명했다"고 본 것 중 인용문이 답변에 실제로 있던 것만 hit다
        claimed=sum(1 for item in result.results if item.verdict == "used"),
    )
    consent.keep(
        user.id, body.store, "evaluate", question=body.question, answer=body.answer,
        result="; ".join(f"{point.label}={item.verdict}:{item.quote or ''}" for point, item in zip(body.points, result.results)),
    )
    return EvaluateResponse.model_validate(result)


class WhySchema(ApiModel):
    choice: str
    alternative: str
    limit: str


class PartSchema(ApiModel):
    name: str
    tech: str
    summary: str
    pitch: str = ""
    why: WhySchema | None = None

    def part(self) -> made.Part:
        why = made.Why(self.why.choice, self.why.alternative, self.why.limit) if self.why else None
        return made.Part(self.name, self.tech, self.summary, self.pitch, why)


class IntroRequest(ApiModel):
    project: PartSchema
    features: list[PartSchema]
    role: str = ""
    story: str = ""  # 어려웠던 문제와 해결 과정


class IntroLineSchema(_Out):
    text: str
    purpose: str
    sources: list[str]
    traced: bool


class IntroResponse(_Out):
    one_minute: list[IntroLineSchema]
    three_minute: list[IntroLineSchema]
    to_confirm: list[str]


@router.post("/intro", response_model=IntroResponse)
async def make_intro(
    body: IntroRequest, request: Request, service: Annotated[IntroService, Depends(get_intro_service)],
    _user: SignedIn,
) -> IntroResponse:
    """면접 준비 화면의 1분·3분 소개. 코드는 받지 않고 분석 결과의 설명만 받는다."""
    started = time.monotonic()
    try:
        result = await service.make(
            body.project.part(), [f.part() for f in body.features], body.role,
            client=request.client.host if request.client else "unknown", story=body.story,
        )
    except rules.EvaluationError as error:
        metrics.record("intro", ok=False, reason=type(error).__name__)
        raise HTTPException(status_code=_STATUS[type(error)], detail=str(error))
    metrics.record("intro", ok=True, ms=int((time.monotonic() - started) * 1000), confirm=len(result.to_confirm))
    return IntroResponse.model_validate(result)


class PolishRequest(ApiModel):
    field: Literal["role", "story"]  # 내가 맡은 역할, 어려웠던 문제와 해결 과정
    text: str = Field(min_length=1)


class PolishResponse(_Out):
    text: str
    missing: list[str]


@router.post("/polish", response_model=PolishResponse)
async def polish_story(
    body: PolishRequest, request: Request, service: Annotated[IntroService, Depends(get_intro_service)],
    _user: SignedIn,
) -> PolishResponse:
    """면접 준비의 내가 맡은 역할이나 어려웠던 문제와 해결 과정을 다듬는다. 받은 글은 저장하지 않는다."""
    started = time.monotonic()
    try:
        result = await service.polish(body.field, body.text, client=request.client.host if request.client else "unknown")
    except rules.EvaluationError as error:
        metrics.record("polish", ok=False, reason=type(error).__name__)
        raise HTTPException(status_code=_STATUS[type(error)], detail=str(error))
    metrics.record("polish", ok=True, field=body.field, ms=int((time.monotonic() - started) * 1000), missing=len(result.missing))
    return PolishResponse.model_validate(result)


class CompareRequest(ApiModel):
    name: str
    summary: str
    choice: str
    reason: str = ""  # 고른 이유(분석 결과의 pitch)
    alternatives: list[str] = Field(min_length=1)
    limit: str


class ComparisonSchema(_Out):
    alternative: str
    why_mine: str
    when_better: str


class CompareResponse(ApiModel):
    comparisons: list[ComparisonSchema]


@router.post("/compare", response_model=CompareResponse)
async def compare_alternatives(
    body: CompareRequest, request: Request, service: Annotated[IntroService, Depends(get_intro_service)],
    _user: SignedIn,
) -> CompareResponse:
    """[선택 이유] 카드의 다른 방법마다 고른 방법과 비교한다. 코드는 받지 않고 받은 글은 저장하지 않는다."""
    started = time.monotonic()
    card = compared.Card(
        body.name, body.summary, body.choice, body.reason,
        tuple(a.strip() for a in body.alternatives if a.strip()), body.limit,
    )
    try:
        result = await service.compare(card, client=request.client.host if request.client else "unknown")
    except ValueError as error:  # 다른 방법이 비어 있음
        raise HTTPException(status_code=422, detail=str(error))
    except rules.EvaluationError as error:
        metrics.record("compare", ok=False, reason=type(error).__name__)
        raise HTTPException(status_code=_STATUS[type(error)], detail=str(error))
    metrics.record("compare", ok=True, ms=int((time.monotonic() - started) * 1000), count=len(result))
    return CompareResponse(comparisons=[ComparisonSchema.model_validate(c) for c in result])


class PointsRequest(ApiModel):
    question: str = Field(min_length=1)
    strong: str = Field(min_length=1)  # 현업자가 납득하는 답변
    weak: str = ""
    follow_up: str = ""
    sources: list[SourceSchema] = []


class MadePointSchema(_Out):
    label: str
    why: str
    follow: str
    keywords: list[str]


class PointsResponse(ApiModel):
    points: list[MadePointSchema]


@router.post("/points", response_model=PointsResponse)
async def make_points(
    body: PointsRequest, request: Request, service: Annotated[IntroService, Depends(get_intro_service)],
    _user: SignedIn,
) -> PointsResponse:
    """채점 기준이 없는 면접 질문에 꼭 짚을 핵심을 만든다. 화면은 질문마다 처음 한 번만 부르고 이 브라우저에 저장한다."""
    started = time.monotonic()
    asked = pointed.Asked(
        body.question, body.strong, body.weak, body.follow_up,
        tuple(pointed.Source(s.path, s.start_line, s.source) for s in body.sources),
    )
    try:
        result = await service.points(asked, client=request.client.host if request.client else "unknown")
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))
    except rules.EvaluationError as error:
        metrics.record("points", ok=False, reason=type(error).__name__)
        raise HTTPException(status_code=_STATUS[type(error)], detail=str(error))
    metrics.record("points", ok=True, ms=int((time.monotonic() - started) * 1000), count=len(result))
    return PointsResponse(points=[MadePointSchema.model_validate(p) for p in result])
