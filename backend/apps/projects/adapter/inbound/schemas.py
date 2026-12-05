from pydantic import BaseModel


class RegisterProjectRequest(BaseModel):
    source_url: str


class ProjectResponse(BaseModel):
    id: str
    source_url: str
