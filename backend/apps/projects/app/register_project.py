from uuid import uuid4

from apps.projects.app.ports.output import ProjectRepository
from apps.projects.domain.project import Project


class RegisterProject:
    def __init__(self, repository: ProjectRepository) -> None:
        self._repository = repository

    def execute(self, source_url: str) -> Project:
        project = Project(id=uuid4().hex, source_url=source_url.strip())
        self._repository.save(project)
        return project
