"""사용 지표의 규칙: 화면이 보낼 수 있는 이벤트와 관리자 화면의 집계. 원문은 다루지 않는다."""
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from typing import Any

Event = tuple[str, str, Mapping[str, Any]]  # (날짜, 종류, 값)

PERIODS = (7, 30, 90)
FEEDBACK_TARGETS = ("ask", "evaluate")
FEEDBACK_REASONS = ("wrong", "vague", "hard", "slow", "other")

REQUESTS_PER_MINUTE = 120


class InvalidEvent(Exception):
    pass


class RateLimited(Exception):
    pass


def _number(props: Mapping[str, Any], key: str, low: int, high: int) -> int:
    value = props.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise InvalidEvent(f"{key} 값이 범위를 벗어났습니다.")
    return value


def client_event(kind: str, props: Mapping[str, Any]) -> dict[str, Any]:
    """화면이 보낸 이벤트에서 정해 둔 값만 꺼낸다. 모르는 종류와 값은 거부한다."""
    if kind in ("tour_start", "example_open", "pdf_export", "result_load"):
        return {}
    if kind == "tour_step":
        return {"step": _number(props, "step", 1, 30)}
    if kind == "tour_end":
        return {"step": _number(props, "step", 1, 30), "finished": props.get("finished") is True}
    if kind == "interview_done":
        total = _number(props, "total", 1, 100)
        return {"items": _number(props, "items", 1, 20), "hit": _number(props, "hit", 0, total), "total": total}
    if kind == "feedback":
        if props.get("target") not in FEEDBACK_TARGETS:
            raise InvalidEvent("target 값이 다릅니다.")
        kept = {"target": props["target"], "up": props.get("up") is True}
        if props.get("reason") in FEEDBACK_REASONS:
            kept["reason"] = props["reason"]
        return kept
    raise InvalidEvent("모르는 이벤트입니다.")


class RateLimit:
    """화면 이벤트를 너무 많이 보내는 클라이언트를 막는다."""

    def __init__(self, limit: int = REQUESTS_PER_MINUTE, seconds: float = 60.0) -> None:
        self._limit, self._seconds = limit, seconds
        self._taken: dict[str, list[float]] = {}

    def take(self, client: str, now: float) -> None:
        recent = [at for at in self._taken.get(client, []) if now - at < self._seconds]
        if len(recent) >= self._limit:
            raise RateLimited("요청이 너무 많습니다.")
        recent.append(now)
        self._taken[client] = recent


def _avg(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def _share(part: float, whole: float) -> float | None:
    return round(part / whole, 3) if whole else None


def _num(props: Mapping[str, Any], key: str) -> float:
    value = props.get(key)
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def _top(counter: Counter[Any], name: str, limit: int = 20) -> list[dict[str, Any]]:
    return [{name: key, "count": count} for key, count in counter.most_common(limit)]


def summarize(events: Iterable[Event], days: int) -> dict[str, Any]:
    by_kind: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    daily: dict[str, Counter[str]] = defaultdict(Counter)
    for day, kind, props in events:
        by_kind[kind].append(props)
        daily[day][kind] += 1

    analyses = by_kind["analysis"]
    done = [p for p in analyses if p.get("status") == "done"]
    seconds = [_num(p, "seconds") for p in done]
    steps = sum(_num(p, "steps") for p in done)
    extensions: dict[str, list[float]] = defaultdict(list)
    for props in by_kind["repo_ext"]:
        extensions[str(props.get("ext"))].append(_num(props, "files"))

    calls = by_kind["llm"]
    efforts: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for props in calls:
        efforts[str(props.get("effort"))].append(props)

    evaluations = by_kind["evaluate"]
    judged = [p for p in evaluations if p.get("ok") is True]
    sessions = by_kind["interview_done"]
    asks = by_kind["ask"]
    feedback = []
    for target in FEEDBACK_TARGETS:
        rows = [p for p in by_kind["feedback"] if p.get("target") == target]
        feedback.append({
            "target": target,
            "up": sum(1 for p in rows if p.get("up") is True),
            "down": sum(1 for p in rows if p.get("up") is not True),
            "reasons": _top(Counter(p["reason"] for p in rows if "reason" in p), "reason"),
        })
    ends = by_kind["tour_end"]
    logins = by_kind["login"]

    return {
        "days": days,
        "daily": [
            {"day": day, "analyses": counts["analysis"], "logins": counts["login"], "asks": counts["ask"],
             "evaluations": counts["evaluate"], "tours": counts["tour_start"]}
            for day, counts in sorted(daily.items())
        ],
        "analysis": {
            "total": len(analyses),
            "done": len(done),
            "failed": sum(1 for p in analyses if p.get("status") == "failed"),
            "canceled": sum(1 for p in analyses if p.get("status") == "canceled"),
            "avgSeconds": _avg(seconds),
            "maxSeconds": max(seconds) if seconds else None,
            "github": sum(1 for p in analyses if p.get("source") == "github"),
            "zip": sum(1 for p in analyses if p.get("source") == "zip"),
            "private": sum(1 for p in analyses if p.get("private") is True),
            "failures": _top(Counter(str(p.get("reason")) for p in analyses if p.get("status") == "failed"), "reason"),
            "avgFiles": _avg([_num(p, "files") for p in analyses if "files" in p]),
            "avgFeatures": _avg([_num(p, "features") for p in done]),
            "avgQuestions": _avg([_num(p, "questions") for p in done]),
            "provenShare": _share(sum(_num(p, "proven") for p in done), steps),
        },
        "extensions": sorted(
            ({"ext": ext, "repos": len(files), "files": int(sum(files))} for ext, files in extensions.items()),
            key=lambda row: (-row["repos"], -row["files"]),
        )[:20],
        "llm": {
            "calls": len(calls),
            "failed": sum(1 for p in calls if p.get("ok") is not True),
            "inputTokens": int(sum(_num(p, "input") for p in calls)),
            "outputTokens": int(sum(_num(p, "output") for p in calls)),
            "avgMs": _avg([_num(p, "ms") for p in calls]),
            "byEffort": [
                {"effort": effort, "calls": len(rows), "failed": sum(1 for p in rows if p.get("ok") is not True),
                 "inputTokens": int(sum(_num(p, "input") for p in rows)),
                 "outputTokens": int(sum(_num(p, "output") for p in rows)),
                 "avgMs": _avg([_num(p, "ms") for p in rows])}
                for effort, rows in sorted(efforts.items())
            ],
        },
        "interview": {
            "evaluations": len(evaluations),
            "failed": len(evaluations) - len(judged),
            "avgMs": _avg([_num(p, "ms") for p in judged]),
            "hitRate": _share(sum(_num(p, "hit") for p in judged), sum(_num(p, "points") for p in judged)),
            "sessions": len(sessions),
            "sessionHitRate": _share(sum(_num(p, "hit") for p in sessions), sum(_num(p, "total") for p in sessions)),
        },
        "ask": {
            "total": len(asks),
            "avgMs": _avg([_num(p, "ms") for p in asks if p.get("status") != "error"]),
            "byStatus": _top(Counter(str(p.get("status")) for p in asks), "status"),
        },
        "feedback": feedback,
        "journey": {
            "tourStarts": len(by_kind["tour_start"]),
            "tourFinished": sum(1 for p in ends if p.get("finished") is True),
            "tourExits": _top(Counter(int(_num(p, "step")) for p in ends if p.get("finished") is not True), "step"),
            "exampleOpens": len(by_kind["example_open"]),
            "logins": sum(1 for p in logins if p.get("ok") is True),
            "loginFailures": sum(1 for p in logins if p.get("ok") is not True),
            "pdfExports": len(by_kind["pdf_export"]),
            "resultLoads": len(by_kind["result_load"]),
        },
    }
