from apps.projects.app.ports.output import ProjectRepository
from apps.projects.domain.project import Project


class InMemoryProjectRepository(ProjectRepository):
    """DB를 정하기 전까지 쓰는 임시 구현. 서버를 끄면 사라진다."""

    def __init__(self) -> None:
        self.items: dict[str, Project] = {}

    def save(self, project: Project) -> None:
        self.items[project.id] = project
