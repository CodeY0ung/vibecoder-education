"""사용 지표: 원문은 저장되지 않고, 관리자만 집계를 본다."""
import pytest
from fastapi.testclient import TestClient

from apps.admin.domain import summary as rules
from core import auth, metrics
from core.config import get_settings
from main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ADMIN_USERS", "github:1, github:2")
    get_settings.cache_clear()
    with TestClient(app) as test_client:
        yield test_client
    get_settings.cache_clear()
    auth._sessions.clear()


def login(client, user_id):
    client.cookies.set(auth.SESSION_COOKIE, auth.open_session(user_id, "이름", "github", None))


def test_record_keeps_only_numbers_and_short_codes():
    metrics.record(
        "ask", status="answer", ms=1200, ok=True, ratio=0.123456,
        question="로그인은 어떻게 동작해?", path="src/app/login.py", long="x" * 41, nested={"a": 1},
    )
    [(_, kind, props)] = metrics.events(1)
    assert kind == "ask"
    assert props == {"status": "answer", "ms": 1200, "ok": True, "ratio": 0.12}


def test_record_never_raises(tmp_path):
    metrics.use(tmp_path)  # 폴더라서 파일로 열 수 없다
    metrics.record("ask", status="answer")


def test_client_event_is_stored_without_extra_values(client):
    response = client.post("/api/events", json={"kind": "tour_end", "props": {"step": 4, "finished": False, "memo": "비밀"}})
    assert response.status_code == 204
    assert metrics.events(1) == [(metrics.events(1)[0][0], "tour_end", {"step": 4, "finished": False})]


@pytest.mark.parametrize("body", [
    {"kind": "analysis", "props": {"status": "done"}},  # 서버만 남기는 종류
    {"kind": "tour_step", "props": {"step": 999}},
    {"kind": "feedback", "props": {"target": "저장소 이름", "up": True}},
    {"kind": "interview_done", "props": {"items": 3, "hit": 9, "total": 6}},
])
def test_unknown_or_out_of_range_event_is_rejected(client, body):
    assert client.post("/api/events", json=body).status_code == 422
    assert metrics.events(1) == []


def test_feedback_drops_unknown_reason(client):
    client.post("/api/events", json={"kind": "feedback", "props": {"target": "ask", "up": False, "reason": "자유 입력"}})
    assert metrics.events(1)[0][2] == {"target": "ask", "up": False}


def test_events_are_rate_limited():
    limit = rules.RateLimit(limit=2, seconds=60)
    limit.take("a", 0)
    limit.take("a", 1)
    limit.take("b", 1)
    with pytest.raises(rules.RateLimited):
        limit.take("a", 2)
    limit.take("a", 61)


def test_summary_requires_admin(client):
    assert client.get("/api/admin/summary").status_code == 401
    login(client, "github:9")
    assert client.get("/api/admin/summary").status_code == 403
    assert client.get("/api/admin/audits").status_code == 403
    assert client.get("/api/me").json()["admin"] is False


def test_admin_sees_summary_and_the_view_is_audited(client):
    metrics.record("analysis", status="done", source="github", private=False, seconds=120.0, files=40,
                   features=5, steps=10, proven=8, questions=15)
    metrics.record("analysis", status="failed", source="zip", private=False, reason="timeout", seconds=300.0)
    metrics.record("repo_ext", ext="py", files=30)
    metrics.record("llm", effort="low", ok=True, ms=4000, input=1000, output=200)
    metrics.record("llm", effort="low", ok=False, ms=9000)
    metrics.record("evaluate", ok=True, ms=8000, points=3, hit=2)
    metrics.record("ask", status="noEvidence", guess=False, ms=5000)
    metrics.record("login", provider="github", ok=True)
    for kind, props in [("tour_start", {}), ("tour_end", {"step": 3, "finished": False}),
                        ("feedback", {"target": "ask", "up": False, "reason": "wrong"})]:
        client.post("/api/events", json={"kind": kind, "props": props})

    login(client, "github:2")
    assert client.get("/api/me").json()["admin"] is True
    data = client.get("/api/admin/summary", params={"days": 30}).json()

    assert data["days"] == 30
    assert data["analysis"] | {"failures": None} == {
        "total": 2, "done": 1, "failed": 1, "canceled": 0, "avgSeconds": 120.0, "maxSeconds": 120.0,
        "github": 1, "zip": 1, "private": 0, "failures": None, "avgFiles": 40.0, "avgFeatures": 5.0,
        "avgQuestions": 15.0, "provenShare": 0.8,
    }
    assert data["analysis"]["failures"] == [{"reason": "timeout", "count": 1}]
    assert data["extensions"] == [{"ext": "py", "repos": 1, "files": 30}]
    assert data["llm"]["calls"] == 2 and data["llm"]["failed"] == 1 and data["llm"]["inputTokens"] == 1000
    assert data["interview"]["hitRate"] == 0.667
    assert data["ask"]["byStatus"] == [{"status": "noEvidence", "count": 1}]
    assert data["feedback"][0] == {"target": "ask", "up": 0, "down": 1, "reasons": [{"reason": "wrong", "count": 1}]}
    assert data["journey"]["tourStarts"] == 1 and data["journey"]["tourExits"] == [{"step": 3, "count": 1}]
    assert data["journey"]["logins"] == 1
    assert len(data["daily"]) == 1 and data["daily"][0]["analyses"] == 2

    audits = client.get("/api/admin/audits").json()
    assert [(row["actor"], row["action"]) for row in audits] == [("github:2", "audit:view"), ("github:2", "summary:30")]


def test_unknown_period_falls_back(client):
    login(client, "github:1")
    assert client.get("/api/admin/summary", params={"days": 5000}).json()["days"] == 7
