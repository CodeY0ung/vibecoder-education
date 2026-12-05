from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from apps.projects.adapter.inbound.schemas import ProjectResponse, RegisterProjectRequest
from apps.projects.app.register_project import RegisterProject
from apps.projects.dependencies import get_register_project
from apps.projects.domain.errors import InvalidSourceUrl

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", status_code=201, response_model=ProjectResponse)
def register_project(
    body: RegisterProjectRequest,
    use_case: Annotated[RegisterProject, Depends(get_register_project)],
) -> ProjectResponse:
    try:
        project = use_case.execute(body.source_url)
    except InvalidSourceUrl:
        raise HTTPException(status_code=422, detail="GitHub 저장소 주소 형식이 아닙니다.")
    return ProjectResponse(id=project.id, source_url=project.source_url)
