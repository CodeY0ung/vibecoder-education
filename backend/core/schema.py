"""API 요청·응답 스키마의 기본형. JSON은 camelCase, 파이썬은 snake_case."""
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
