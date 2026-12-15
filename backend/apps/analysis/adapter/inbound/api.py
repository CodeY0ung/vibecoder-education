import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from apps.analysis.adapter.inbound.schemas import AnalysisJobResponse, AnalysisSchema, CreateAnalysisRequest
from apps.analysis.adapter.inbound.upload import receive_zip
from apps.analysis.app.job_service import JobService
from apps.analysis.dependencies import get_job_service
from apps.analysis.domain import errors
from apps.analysis.domain.job import Job
from apps.analysis.app.job_service import ADJUSTABLE
from core import metrics
from core.auth import CurrentUser, get_current_user

logger = logging.getLogger(__name__)

_SWEEP_SECONDS = 60
_STATUS = {
    errors.InvalidSource: 422,
    errors.LimitExceeded: 413,
    errors.QueueFull: 429,
    errors.RateLimited: 429,
    errors.LlmFailed: 502,
    errors.LoginRequired: 401,
    errors.RepositoryNotFound: 404,
    errors.JobNotFound: 404,
    errors.UpstreamFailed: 502,
}


async def _sweep_forever(service: JobService) -> None:
    while True:
        await asyncio.sleep(_SWEEP_SECONDS)
        try:
            await service.sweep()
        except Exception as error:  # 청소가 한 번 실패해도 계속 돈다
            logger.error("sweep failed error=%s", type(error).__name__)


@asynccontextmanager
async def _lifespan(app):
    # 테스트에서 바꿔 끼운 서비스도 같은 방식으로 쓴다
    service = app.dependency_overrides.get(get_job_service, get_job_service)()
    service.clear_leftovers()
    sweeper = asyncio.create_task(_sweep_forever(service))
    try:
        yield
    finally:
        sweeper.cancel()
        with suppress(asyncio.CancelledError):
            await sweeper
        await service.shutdown()


# 형식은 docs/specs/api.md
router = APIRouter(prefix="/api/analyses", tags=["analysis"], lifespan=_lifespan)

Service = Annotated[JobService, Depends(get_job_service)]
User = Annotated[CurrentUser | None, Depends(get_current_user)]


_LIMITS = (errors.RateLimited, errors.QueueFull, errors.LimitExceeded)


def _configure(service: JobService) -> None:
    """관리자가 바꾼 한도를 접수 전에 반영한다."""
    stored = metrics.settings()
    service.configure({name: int(stored[name]) if stored.get(name, "").isdigit() else None for name in ADJUSTABLE})


def _http_error(error: errors.AnalysisError) -> HTTPException:
    if isinstance(error, _LIMITS):
        metrics.record("limit", reason=type(error).__name__)
    return HTTPException(status_code=_STATUS[type(error)], detail=str(error))


def _client(request: Request, user: CurrentUser | None) -> tuple[str, ...]:
    # 프록시 뒤에서는 uvicorn이 실제 주소를 넣어 주어야 한다 (--proxy-headers)
    address = request.client.host if request.client else "unknown"
    # 로그인했으면 계정과 주소를 둘 다 센다. 계정을 여러 개 만들어 한도를 늘리지 못하게
    return (address, f"user:{user.id}") if user else (address,)


def _require_login(user: CurrentUser | None) -> None:
    # 분석은 LLM 비용이 들어 로그인한 사람만 한다. 화면을 거치지 않고 주소를 직접 불러도 막는다
    if user is None:
        raise _http_error(errors.LoginRequired("분석은 로그인한 뒤에 할 수 있어요. 예시 프로젝트는 로그인 없이 볼 수 있어요."))


def _response(service: JobService, job: Job) -> AnalysisJobResponse:
    return AnalysisJobResponse(
        id=job.id,
        status=job.status,
        queue_position=service.queue_position(job.id),
        step=job.step,
        error=job.error,
        result=AnalysisSchema.dump(job.result) if job.result else None,
    )


@router.post("", status_code=202, response_model=AnalysisJobResponse)
async def create_analysis(
    body: CreateAnalysisRequest,
    request: Request,
    service: Service,
    user: Annotated[CurrentUser | None, Depends(get_current_user)],
) -> AnalysisJobResponse:
    _require_login(user)
    _configure(service)
    try:
        job = await service.submit_repository(
            body.source_url, logged_in=user is not None, client=_client(request, user),
            user=user.id if user else None, token=user.github_token if user else None,
        )
    except errors.AnalysisError as error:
        raise _http_error(error)
    return _response(service, job)


@router.post(
    "/upload",
    status_code=202,
    response_model=AnalysisJobResponse,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["file"],
                        "properties": {"file": {"type": "string", "format": "binary"}},
                    }
                }
            },
        }
    },
)
async def upload_analysis(request: Request, service: Service, user: User) -> AnalysisJobResponse:
    _require_login(user)  # 파일을 받기 전에 거절한다
    _configure(service)
    client = _client(request, user)
    try:
        job_id, archive = service.reserve_upload(client)
        accepted = False
        try:
            name = await receive_zip(request, archive, service.limits.upload_bytes)
            job = await service.submit_upload(job_id, name, client)
            accepted = True
        finally:  # 오류든 연결 끊김이든 접수하지 못하면 지운다
            if not accepted:
                service.discard(job_id)
    except errors.AnalysisError as error:
        raise _http_error(error)
    return _response(service, job)


@router.get("/{job_id}", response_model=AnalysisJobResponse)
async def get_analysis(job_id: str, service: Service, user: User) -> AnalysisJobResponse:
    try:
        return _response(service, service.get(job_id, user.id if user else None))
    except errors.AnalysisError as error:
        raise _http_error(error)


@router.delete("/{job_id}", status_code=204)
async def cancel_analysis(job_id: str, service: Service, user: User) -> None:
    try:
        await service.cancel(job_id, user.id if user else None)
    except errors.AnalysisError as error:
        raise _http_error(error)
