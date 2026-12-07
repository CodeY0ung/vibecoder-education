from typing import Any

from apps.admin.app.ports.output import MetricsStore
from core import metrics


class CoreMetrics(MetricsStore):
    def record(self, kind: str, props: dict[str, Any]) -> None:
        metrics.record(kind, **props)

    def events(self, days: int) -> list[tuple[str, str, dict[str, Any]]]:
        return metrics.events(days)

    def audit(self, actor: str, action: str) -> None:
        metrics.audit(actor, action)

    def audits(self, limit: int) -> list[tuple[float, str, str]]:
        return metrics.audits(limit)
