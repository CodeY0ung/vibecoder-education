"""면접 질문과 면접 항목의 JSON 스키마. 4번 면접 담당 파일이다."""
from apps.analysis.adapter.inbound.schemas_base import EvidenceSchema, _Part


class QuestionSchema(_Part):
    id: str
    q: str
    weak: str
    strong: str
    follow_up: str | None = None
    evidence: list[EvidenceSchema] | None = None
    inferred: bool
    level: int  # 1 기본, 2 심화, 3 압박


class PointSchema(_Part):
    label: str
    why: str
    follow: str
    keywords: list[str]


class InterviewItemSchema(_Part):
    question_id: str
    path: list[str]
    points: list[PointSchema]
