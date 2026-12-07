from typing import Any

from pydantic import ConfigDict, Field

from apps.analysis.domain.job import Status
from apps.analysis.domain.map import MapNode
from core.schema import ApiModel


class CreateAnalysisRequest(ApiModel):
    source_url: str


class _Part(ApiModel):
    model_config = ConfigDict(from_attributes=True)


class PositionSchema(_Part):
    x: float
    y: float


class WhySchema(_Part):
    choice: str
    alternative: str
    limit: str


class EdgeSchema(_Part):
    # from, to는 파이썬 예약어라 별칭으로 내보낸다
    source: str = Field(serialization_alias="from")
    target: str = Field(serialization_alias="to")
    label: str


class NoteSchema(_Part):
    start: int = Field(serialization_alias="from")
    end: int = Field(serialization_alias="to")
    title: str
    body: str


class CodeSchema(_Part):
    path: str
    start_line: int
    source: str
    notes: list[NoteSchema]


class MapNodeSchema(_Part):
    id: str
    name: str
    tech: str
    summary: str
    pitch: str
    why: WhySchema | None = None
    pos: PositionSchema
    children: list["MapNodeSchema"] | None = None
    edges: list[EdgeSchema] | None = None
    code: CodeSchema | None = None
    questions: list[Any]
    inferred: bool

    @classmethod
    def dump(cls, node: MapNode) -> dict[str, Any]:
        """응답에 넣는 JSON. 값이 없는 항목은 뺀다."""
        return cls.model_validate(node).model_dump(by_alias=True, exclude_none=True)


class AnalysisJobResponse(ApiModel):
    id: str
    status: Status
    queue_position: int | None
    step: int
    error: str | None
    result: dict[str, Any] | None = None  # Analysis. 지도 생성(A4)부터 채운다.
