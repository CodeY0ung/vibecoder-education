"""분석 요청 횟수 제한. LLM 비용이 새지 않게 최근 한 시간의 접수 수를 센다."""
from collections import deque

from apps.analysis.domain.errors import RateLimited

HOUR = 3600.0


class RateLimit:
    def __init__(self, per_client: int, total: int) -> None:
        self._per_client = per_client
        self._total = total
        self._accepted: deque[tuple[float, tuple[str, ...]]] = deque()

    def resize(self, per_client: int, total: int) -> None:
        self._per_client, self._total = per_client, total

    def check(self, client: str | tuple[str, ...], now: float) -> None:
        """client가 여러 개(계정과 주소)면 어느 하나라도 한도를 넘으면 거절한다."""
        while self._accepted and now - self._accepted[0][0] >= HOUR:
            self._accepted.popleft()
        keys = _keys(client)
        if any(sum(1 for _, who in self._accepted if key in who) >= self._per_client for key in keys):
            raise RateLimited(f"분석은 한 시간에 {self._per_client}번까지 할 수 있습니다. 잠시 후 다시 시도해 주세요.")
        if len(self._accepted) >= self._total:
            raise RateLimited("지금은 분석 요청이 많습니다. 잠시 후 다시 시도해 주세요.")

    def record(self, client: str | tuple[str, ...], now: float) -> None:
        self._accepted.append((now, _keys(client)))


def _keys(client: str | tuple[str, ...]) -> tuple[str, ...]:
    return (client,) if isinstance(client, str) else client
