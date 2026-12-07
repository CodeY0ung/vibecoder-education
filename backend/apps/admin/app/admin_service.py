"""화면 이벤트 기록과 관리자 화면의 집계."""
import time
from collections.abc import Callable, Mapping
from typing import Any

from apps.admin.app.ports.output import MetricsStore
from apps.admin.domain import summary as rules

AUDIT_LIMIT = 100


class AdminService:
    def __init__(self, store: MetricsStore, clock: Callable[[], float] = time.monotonic) -> None:
        self._store = store
        self._clock = clock
        self._rate = rules.RateLimit()

    def track(self, kind: str, props: Mapping[str, Any], client: str) -> None:
        self._rate.take(client, self._clock())
        self._store.record(kind, rules.client_event(kind, props))

    def summary(self, days: int, actor: str) -> dict[str, Any]:
        days = days if days in rules.PERIODS else rules.PERIODS[0]
        self._store.audit(actor, f"summary:{days}")
        return rules.summarize(self._store.events(days), days)

    def audits(self, actor: str) -> list[tuple[float, str, str]]:
        self._store.audit(actor, "audit:view")
        return self._store.audits(AUDIT_LIMIT)
