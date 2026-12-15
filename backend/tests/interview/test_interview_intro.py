"""면접 준비의 1분·3분 소개: 3분 소개는 코드가 1분 소개 뒤에 이어 붙인다."""
import pytest
from fastapi.testclient import TestClient

from apps.interview.app.intro_service import IntroService
from apps.interview.app.ports.output import Judge
from apps.interview.dependencies import get_intro_service
from apps.interview.domain import evaluation as rules
from main import app

WHY = {"choice": "정원 확인과 저장을 한 묶음으로 처리합니다.", "alternative": "행 잠금", "limit": "충돌하면 다시 시도해야 합니다."}
BODY = {
    "project": {"name": "모여봐", "tech": "Next.js, PostgreSQL", "summary": "스터디 모집 서비스", "pitch": "모임을 만들고 참여합니다."},
    "features": [{"name": "모임 참여", "tech": "Prisma", "summary": "정원을 확인하고 참여합니다.", "why": WHY}],
    "role": "혼자 만들었습니다.",
}
REPLY = {"oneMinute": " 스터디 모집 서비스 모여봐입니다. ", "rest": "구조는 화면과 서버로 나뉩니다.",
         "toConfirm": ["만든 이유", " ", "만든 이유", "사용자 수"]}


class FakeJudge(Judge):
    def __init__(self, reply):
        self.reply, self.prompts, self.systems = reply, [], []

    async def ask(self, system, prompt, schema):
        self.prompts.append(prompt)
        self.systems.append(system)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


@pytest.fixture
def post():
    def send(reply, body=BODY, service=None):
        judge = FakeJudge(reply)
        app.dependency_overrides[get_intro_service] = lambda: service or IntroService(judge)
        try:
            return TestClient(app).post("/api/interview/intro", json=body), judge
        finally:
            app.dependency_overrides.pop(get_intro_service, None)
    return send


def test_three_minute_intro_starts_with_the_one_minute_intro(post):
    response, judge = post(REPLY)
    assert response.status_code == 200
    data = response.json()
    assert data["oneMinute"] == "스터디 모집 서비스 모여봐입니다."
    assert data["threeMinute"] == "스터디 모집 서비스 모여봐입니다.\n\n구조는 화면과 서버로 나뉩니다."
    assert data["toConfirm"] == ["만든 이유", "사용자 수"]  # 빈 줄과 겹치는 줄은 뺀다
    # 코드가 아니라 설명과 역할만 보낸다
    prompt = judge.prompts[0]
    assert "선택: 정원 확인과 저장을 한 묶음으로 처리합니다." in prompt and "혼자 만들었습니다." in prompt


def test_empty_role_is_marked_for_the_model(post):
    _, judge = post(REPLY, {**BODY, "role": ""})
    assert "## 역할\n(비어 있음)" in judge.prompts[0]


@pytest.mark.parametrize("reply", [
    {"oneMinute": "", "rest": "뒤", "toConfirm": []},
    {"oneMinute": "앞"},
    rules.JudgeFailed("AI 응답이 시간 안에 오지 않았습니다."),
])
def test_unusable_intro_is_a_502(post, reply):
    response, _ = post(reply)
    assert response.status_code == 502 and isinstance(response.json()["detail"], str)


def test_too_long_role_is_rejected_without_calling_the_model(post):
    response, judge = post(REPLY, {**BODY, "role": "가" * 301})
    assert response.status_code == 413 and judge.prompts == []


def test_too_many_requests_get_429(post):
    service = IntroService(FakeJudge(REPLY), clock=lambda: 0.0)
    service._rate = rules.RateLimit(limit=1)
    assert post(REPLY, service=service)[0].status_code == 200
    assert post(REPLY, service=service)[0].status_code == 429
