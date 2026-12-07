from typing import Any

from apps.analysis.domain.job import Status
from core.schema import ApiModel


class CreateAnalysisRequest(ApiModel):
    source_url: str


class AnalysisJobResponse(ApiModel):
    id: str
    status: Status
    queue_position: int | None
    step: int
    error: str | None
    result: dict[str, Any] | None = None  # Analysis. 지도 생성(A4)부터 채운다.
