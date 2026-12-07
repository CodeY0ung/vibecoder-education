from abc import ABC, abstractmethod
from typing import Any


class MetricsStore(ABC):
    @abstractmethod
    def record(self, kind: str, props: dict[str, Any]) -> None: ...

    @abstractmethod
    def events(self, days: int) -> list[tuple[str, str, dict[str, Any]]]:
        """최근 days일의 (날짜, 종류, 값)."""

    @abstractmethod
    def audit(self, actor: str, action: str) -> None: ...

    @abstractmethod
    def audits(self, limit: int) -> list[tuple[float, str, str]]:
        """최근 것부터 (시각, 관리자, 한 일)."""
