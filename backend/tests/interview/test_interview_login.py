"""면접의 AI 기능은 로그인한 사람만 쓴다. 손님은 모델을 부르기 전에 401로 돌려보낸다 (LLM 비용 남용 방지)."""
import pytest
from fastapi.testclient import TestClient

from apps.interview.app.evaluate_service import EvaluateService
from apps.interview.app.intro_service import IntroService
from apps.interview.app.ports.output import Judge
from apps.interview.dependencies import get_evaluate_service, get_intro_service
from main import app

PART = {"name": "모여봐", "tech": "Next.js", "summary": "스터디 모집"}
BODIES = {
    "evaluate": {"question": "q", "points": [{"label": "a", "why": "b"}], "answer": "답", "sources": []},
    "intro": {"project": PART, "features": [PART]},
    "polish": {"field": "role", "text": "백엔드를 맡았습니다."},
    "compare": {"name": "n", "summary": "s", "choice": "c", "alternatives": ["d"], "limit": "l"},
    "points": {"question": "q", "strong": "s"},
}


class Counting(Judge):
    def __init__(self):
        self.calls = 0

    async def ask(self, system, prompt, schema):
        self.calls += 1
        raise AssertionError("손님 요청에서 모델을 부르면 안 됨")


@pytest.mark.parametrize("path", BODIES)
def test_guests_get_401_without_calling_the_model(path):
    judge = Counting()
    app.dependency_overrides[get_evaluate_service] = lambda: EvaluateService(judge)
    app.dependency_overrides[get_intro_service] = lambda: IntroService(judge)
    try:
        response = TestClient(app).post(f"/api/interview/{path}", json=BODIES[path])
    finally:
        app.dependency_overrides.pop(get_evaluate_service, None)
        app.dependency_overrides.pop(get_intro_service, None)
    assert response.status_code == 401
    assert judge.calls == 0
