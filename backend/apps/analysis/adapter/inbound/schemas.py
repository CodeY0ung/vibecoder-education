"""분석 요청과 작업 응답의 JSON 스키마. 1번 분석 입력·속도 담당 파일이다. 지도는 map_schemas.py, 질문은 question_schemas.py."""
from datetime import datetime
from typing import Any

from apps.analysis.adapter.inbound.map_schemas import MapNodeSchema
from apps.analysis.adapter.inbound.question_schemas import InterviewItemSchema
from apps.analysis.adapter.inbound.schemas_base import _Part
from apps.analysis.domain.job import Analysis, Status
from core.schema import ApiModel


class CreateAnalysisRequest(ApiModel):
    source_url: str


class SourceSchema(_Part):
    type: str
    name: str
    url: str | None
    private: bool
    commit: str | None = None  # 40자 커밋 번호. zip이면 null


class AnalysisSchema(_Part):
    id: str
    created_at: datetime
    source: SourceSchema
    map: MapNodeSchema
    interview: list[InterviewItemSchema]

    @classmethod
    def dump(cls, analysis: Analysis) -> dict[str, Any]:
        data = cls.model_validate(analysis).model_dump(mode="json", by_alias=True)
        data["map"] = MapNodeSchema.dump(analysis.map)  # 지도의 빈 항목은 빼고, source.url의 null은 남긴다
        return data


class AnalysisJobResponse(ApiModel):
    id: str
    status: Status
    queue_position: int | None
    step: int
    error: str | None
    result: dict[str, Any] | None = None  # done일 때의 Analysis
