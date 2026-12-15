"""내가 맡은 역할, 어려웠던 문제와 해결 과정 다듬기: 적지 않은 사실(숫자)은 보태지 않는다."""
import pytest
from fastapi.testclient import TestClient

from apps.interview.app.intro_service import IntroService
from apps.interview.app.ports.output import Judge
from apps.interview.dependencies import get_intro_service
from apps.interview.domain import evaluation as rules
from core.auth import CurrentUser, get_current_user
from main import app

STORY = "마지막 자리에 두명 동시에 누르면 둘다 들어가짐. 트랜잭션 묶고 serializable로 바꿈. 한명만 성공함"
GOOD = {"text": " 가장 어려웠던 문제는 마지막 한 자리에 두 사람이 동시에 들어가는 것이었습니다. ",
        "missing": ["개선 계획", " ", "개선 계획", "고른 이유"]}


class Replies(Judge):
    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []

    async def ask(self, system, prompt, schema):
        self.prompts.append(prompt)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


@pytest.fixture
def post():
    def send(*replies, story=STORY, field="story", service=None):
        judge = Replies(*replies)
        app.dependency_overrides[get_intro_service] = lambda: service or IntroService(judge)
        app.dependency_overrides[get_current_user] = lambda: CurrentUser("tester")
        try:
            return TestClient(app).post("/api/interview/polish", json={"field": field, "text": story}), judge
        finally:
            app.dependency_overrides.pop(get_intro_service, None)
            app.dependency_overrides.pop(get_current_user, None)
    return send


def test_polished_text_and_missing_parts(post):
    response, judge = post(GOOD)
    assert response.status_code == 200
    assert response.json() == {"text": GOOD["text"].strip(), "missing": ["개선 계획", "고른 이유"]}
    assert judge.prompts == [f"## 메모\n{STORY}"]


def test_new_numbers_are_retried_once(post):
    made_up = {"text": "동시 요청 100건 시험에서 초과가 0건이었습니다.", "missing": []}
    response, judge = post(made_up, GOOD)
    assert response.status_code == 200 and len(judge.prompts) == 2
    assert response.json()["text"] == GOOD["text"].strip()


def test_new_numbers_twice_is_a_502(post):
    made_up = {"text": "3번 시도했습니다.", "missing": []}
    response, judge = post(made_up, made_up)
    assert response.status_code == 502 and len(judge.prompts) == 2


def test_numbers_the_user_wrote_are_kept(post):
    reply = {"text": "정원 10명 모임에서 11명이 들어갔습니다.", "missing": []}
    response, _ = post(reply, story="정원 10명인데 11명 들어감")
    assert response.status_code == 200


@pytest.mark.parametrize("reply", [{"text": "  ", "missing": []}, {"text": "글"}, rules.JudgeFailed("시간 초과")])
def test_unusable_reply_is_a_502(post, reply):
    assert post(reply)[0].status_code == 502


def test_empty_or_too_long_story_is_rejected_without_calling_the_model(post):
    response, judge = post(GOOD, story="")
    assert response.status_code == 422 and judge.prompts == []
    response, judge = post(GOOD, story="가" * 1001)
    assert response.status_code == 413 and judge.prompts == []


def test_role_uses_its_own_prompt_and_limit(post):
    reply = {"text": "혼자 만들었고 화면과 서버를 모두 맡았습니다.", "missing": ["직접 만든 기능"]}
    response, _ = post(reply, story="혼자 다 함", field="role")
    assert response.status_code == 200 and response.json()["missing"] == ["직접 만든 기능"]
    response, judge = post(reply, story="가" * 301, field="role")
    assert response.status_code == 413 and judge.prompts == []
    assert post(reply, field="code")[0].status_code == 422
