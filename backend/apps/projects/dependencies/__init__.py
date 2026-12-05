"""구현을 포트에 연결하는 곳."""
from apps.projects.adapter.outbound.memory_repository import InMemoryProjectRepository
from apps.projects.app.register_project import RegisterProject

_repository = InMemoryProjectRepository()


def get_register_project() -> RegisterProject:
    return RegisterProject(_repository)
