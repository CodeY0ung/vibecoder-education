"""채점 기준이 없는 질문의 핵심 만들기: 2~3개, 칸이 비거나 길면 한 번 더 묻고, 낱말은 소문자·공백 없이."""
import pytest
from fastapi.testclient import TestClient

from apps.interview.app.intro_service import IntroService
from apps.interview.app.ports.output import Judge
from apps.interview.dependencies import get_intro_service
from core.auth import CurrentUser, get_current_user
from main import app

BODY = {
    "question": "정원이 1자리 남았을 때 두 명이 동시에 누르면 어떻게 되나요?",
    "strong": "확인만으로는 둘 다 통과할 수 있습니다. Serializable 트랜잭션으로 묶어 하나를 실패시킵니다.",
    "weak": "트랜잭션을 써서 괜찮습니다.",
    "followUp": "트래픽이 많아지면 단점은요?",
    "sources": [{"path": "app/api/join/route.ts", "startLine": 10, "source": "await prisma.$transaction(...)"}],
}
GOOD = {"points": [
    {"label": " 경쟁 상태가 생기는 이유 ", "why": "확인만으로는 둘 다 통과합니다.", "follow": "if문으로 확인하는데 왜 문제가 되죠?",
     "keywords": ["경쟁 상태", "Race", "race", "a"]},
    {"label": "트랜잭션과 격리 수준", "why": "무엇이 막아 주는지 말해야 합니다.", "follow": "코드에서는 무엇으로 막았나요?",
     "keywords": ["Serializable"]},
]}


class Replies(Judge):
    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []

    async def ask(self, system, prompt, schema):
        self.prompts.append(prompt)
        return self.replies.pop(0)


@pytest.fixture
def post():
    def send(*replies, body=None):
        judge = Replies(*replies)
        app.dependency_overrides[get_intro_service] = lambda: IntroService(judge)
        app.dependency_overrides[get_current_user] = lambda: CurrentUser("tester")
        try:
            return TestClient(app).post("/api/interview/points", json=body or BODY), judge
        finally:
            app.dependency_overrides.pop(get_intro_service, None)
            app.dependency_overrides.pop(get_current_user, None)
    return send


def test_points_come_back_trimmed_with_clean_keywords(post):
    response, judge = post(GOOD)
    assert response.status_code == 200
    first = response.json()["points"][0]
    assert first["label"] == "경쟁 상태가 생기는 이유"
    assert first["keywords"] == ["경쟁상태", "race"]
    assert len(response.json()["points"]) == 2
    prompt = judge.prompts[0]
    assert BODY["strong"] in prompt and "app/api/join/route.ts (10줄부터)" in prompt and BODY["weak"] in prompt


def test_wrong_count_is_asked_once_more(post):
    one = {"points": GOOD["points"][:1]}
    response, judge = post(one, GOOD)
    assert response.status_code == 200 and len(judge.prompts) == 2


def test_wrong_twice_is_a_502(post):
    empty = {"points": [{**GOOD["points"][0], "follow": " "}, GOOD["points"][1]]}
    response, judge = post(empty, empty)
    assert response.status_code == 502 and len(judge.prompts) == 2


def test_blank_strong_answer_is_rejected_before_the_model(post):
    response, judge = post(body={**BODY, "strong": ""})
    assert response.status_code == 422 and judge.prompts == []


def test_too_much_code_is_a_413(post):
    big = {**BODY, "sources": [{"path": "a.ts", "startLine": 1, "source": "x" * 13_000}]}
    response, judge = post(body=big)
    assert response.status_code == 413 and judge.prompts == []
