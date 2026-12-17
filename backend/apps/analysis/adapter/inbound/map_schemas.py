"""지도(MapNode)의 JSON 스키마. 2번 분석 품질 담당 파일이다."""
from typing import Any

from pydantic import Field

from apps.analysis.adapter.inbound.question_schemas import QuestionSchema
from apps.analysis.adapter.inbound.schemas_base import EvidenceSchema, _Part
from apps.analysis.domain.map import MapNode


class PositionSchema(_Part):
    x: float
    y: float


class WhySchema(_Part):
    name: str = ""
    choice: str
    alternative: str
    limit: str


class EdgeSchema(_Part):
    # from, to는 파이썬 예약어라 별칭으로 내보낸다
    source: str = Field(serialization_alias="from")
    target: str = Field(serialization_alias="to")
    label: str
    guessed: bool


class PartSchema(_Part):
    id: str
    layer: int
    name: str
    tech: str
    summary: str


class LinkSchema(_Part):
    source: str = Field(serialization_alias="from")
    target: str = Field(serialization_alias="to")
    label: str


class ArchitectureSchema(_Part):
    parts: list[PartSchema]
    links: list[LinkSchema]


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


class SegmentSchema(_Part):
    source: str = Field(serialization_alias="from")
    target: str = Field(serialization_alias="to")
    steps: list[str]
    failure: bool
    source_side: str | None = Field(default=None, serialization_alias="fromSide")
    target_side: str | None = Field(default=None, serialization_alias="toSide")


class IoSchema(_Part):
    receives: str
    passes: str
    branches: list[str]
    side: str | None = None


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
    flow: bool | None = None
    architecture: ArchitectureSchema | None = None
    segments: list[SegmentSchema] | None = None
    io: IoSchema | None = None
    questions: list[QuestionSchema]
    evidence: list[EvidenceSchema] | None = None
    inferred: bool

    @classmethod
    def dump(cls, node: MapNode) -> dict[str, Any]:
        """응답에 넣는 JSON. 값이 없는 항목은 뺀다."""
        return cls.model_validate(node).model_dump(by_alias=True, exclude_none=True)
