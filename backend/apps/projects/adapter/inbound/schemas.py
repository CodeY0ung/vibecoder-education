from core.schema import ApiModel


class RegisterProjectRequest(ApiModel):
    source_url: str


class ProjectResponse(ApiModel):
    id: str
    source_url: str
