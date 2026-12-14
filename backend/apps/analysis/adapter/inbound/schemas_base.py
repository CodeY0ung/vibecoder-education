"""결과 JSON 스키마가 함께 쓰는 바탕과 근거. 2번 분석 품질 담당 파일이다."""
from pydantic import ConfigDict

from core.schema import ApiModel


class _Part(ApiModel):
    model_config = ConfigDict(from_attributes=True)


class EvidenceSchema(_Part):
    path: str
    start_line: int
    end_line: int
