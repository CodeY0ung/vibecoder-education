"""화면 이벤트 기록과 관리자 화면: 집계, 설정, 기록, 내보내기. 관리자가 한 일은 모두 감사 로그에 남긴다."""
import time
from collections.abc import Callable, Mapping
from typing import Any

from apps.admin.app.ports.output import MetricsStore
from apps.admin.domain import summary as rules

AUDIT_LIMIT = 100
COST_WARNING_SHARE = 0.8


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
        data = rules.summarize(
            self._store.events(days), days, self._store.events(days, skip=days), self._store.prices()
        )
        data["consents"] = self._store.consents()
        cap, today = self._cost_cap(), round(self._store.cost_today(), 4)
        data["costToday"] = today
        data["costLimit"] = cap
        if cap > 0 and today >= cap * COST_WARNING_SHARE:
            data["warnings"].insert(0, f"오늘 LLM 비용이 ${today:.2f}로 하루 상한 ${cap:.2f}의 80%를 넘었습니다.")
        return data

    def _cost_cap(self) -> float:
        try:
            return float(self._store.settings().get("daily_cost_limit") or 0)
        except ValueError:
            return 0.0

    # 설정

    def settings(self, actor: str) -> dict[str, str]:
        self._store.audit(actor, "settings:view")
        return self._store.settings()

    def change_setting(self, name: str, value: Any, actor: str) -> dict[str, str]:
        stored = rules.setting(name, value)
        self._store.set_setting(name, stored)
        self._store.audit(actor, f"setting:{name}={stored}")
        return self._store.settings()

    # 기록: 제한값 조정 제안, 파서 추가 대상, 검토할 항목 등

    def notes(self) -> list[tuple[int, float, str, str, bool, str]]:
        return self._store.notes()

    def add_note(self, area: str, text: str, actor: str) -> None:
        self._store.add_note(actor, area, rules.note(area, text))
        self._store.audit(actor, f"note:add:{area}")

    def finish_note(self, note_id: int, done: bool, actor: str) -> bool:
        changed = self._store.set_note_done(note_id, done)
        if changed:
            self._store.audit(actor, f"note:{'done' if done else 'reopen'}:{note_id}")
        return changed

    # 감사 로그와 내보내기

    def audits(self, actor: str) -> list[tuple[float, str, str]]:
        self._store.audit(actor, "audit:view")
        return self._store.audits(AUDIT_LIMIT)

    def export(self, days: int, actor: str) -> str:
        """날짜와 종류별 개수를 CSV로. 숫자만 들어 있다."""
        days = days if days in rules.PERIODS else rules.PERIODS[0]
        self._store.audit(actor, f"export:csv:{days}")
        lines = ["day,kind,count"] + [f"{day},{kind},{count}" for day, kind, count in self._store.daily_counts(days)]
        return "\n".join(lines) + "\n"
