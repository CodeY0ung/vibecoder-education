from abc import ABC, abstractmethod

from apps.projects.domain.project import Project


class ProjectRepository(ABC):
    @abstractmethod
    def save(self, project: Project) -> None: ...
