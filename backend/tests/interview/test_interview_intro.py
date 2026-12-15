"""면접 준비의 1분·3분 소개: 3분 소개는 코드가 1분 소개 뒤에 이어 붙인다."""
import pytest
from fastapi.testclient import TestClient

from apps.interview.app.intro_service import IntroService
from apps.interview.app.ports.output import Judge
from apps.interview.dependencies import get_intro_service
from apps.interview.domain import evaluation as rules
from core.auth import CurrentUser, get_current_user
from main import app

WHY = {"choice": "정원 확인과 저장을 한 묶음으로 처리합니다.", "alternative": "행 잠금", "limit": "충돌하면 다시 시도해야 합니다."}
BODY = {
    "project": {"name": "모여봐", "tech": "Next.js, PostgreSQL", "summary": "스터디 모집 서비스", "pitch": "모임을 만들고 참여합니다."},
    "features": [{"name": "모임 참여", "tech": "Prisma", "summary": "정원을 확인하고 참여합니다.", "why": WHY}],
    "role": "혼자 만들었습니다.",
}
def line(text, purpose="첫인상을 정합니다.", sources=("전체",)):
    return {"text": text, "purpose": purpose, "from": list(sources)}


REPLY = {
    "oneMinute": [line(" 스터디 모집 서비스 모여봐입니다. "), line("혼자 만들었습니다.", sources=["역할"])],
    "rest": [line("정원 확인과 저장을 한 묶음으로 처리했습니다.", "기술 선택 이유를 보여 줍니다.", ["모임 참여", "모임 참여"]),
             line("사용자 수는 (확인 필요)입니다.", "성과를 묻는 질문에 대비합니다.", []),
             line("결제도 붙였습니다.", "지어낸 출처", ["결제"]),
             line("  ")],
    "toConfirm": ["만든 이유", " ", "만든 이유", "사용자 수"],
}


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
        app.dependency_overrides[get_current_user] = lambda: CurrentUser("tester")
        try:
            return TestClient(app).post("/api/interview/intro", json=body), judge
        finally:
            app.dependency_overrides.pop(get_intro_service, None)
            app.dependency_overrides.pop(get_current_user, None)
    return send


def test_three_minute_intro_starts_with_the_one_minute_intro(post):
    response, judge = post(REPLY)
    assert response.status_code == 200
    data = response.json()
    assert [x["text"] for x in data["oneMinute"]] == ["스터디 모집 서비스 모여봐입니다.", "혼자 만들었습니다."]
    assert data["threeMinute"][:2] == data["oneMinute"]
    assert [x["text"] for x in data["threeMinute"][2:]] == [
        "정원 확인과 저장을 한 묶음으로 처리했습니다.", "사용자 수는 (확인 필요)입니다.", "결제도 붙였습니다."]  # 빈 문장은 뺀다
    assert data["toConfirm"] == ["만든 이유", "사용자 수"]  # 빈 줄과 겹치는 줄은 뺀다
    # 코드가 아니라 설명과 역할만 보낸다
    prompt = judge.prompts[0]
    assert "선택: 정원 확인과 저장을 한 묶음으로 처리합니다." in prompt and "혼자 만들었습니다." in prompt


def test_each_line_says_why_it_is_needed_and_where_it_came_from(post):
    lines = post(REPLY)[0].json()["threeMinute"]
    assert lines[0] == {"text": "스터디 모집 서비스 모여봐입니다.", "purpose": "첫인상을 정합니다.",
                        "sources": ["프로젝트 전체"], "traced": True}
    assert (lines[1]["sources"], lines[1]["traced"]) == (["내가 적은 역할"], True)
    assert (lines[2]["sources"], lines[2]["traced"]) == (['기능 "모임 참여"'], True)  # 겹친 출처는 한 번
    assert (lines[3]["sources"], lines[3]["traced"]) == ([], False)  # 근거 없음
    assert (lines[4]["sources"], lines[4]["traced"]) == ([], False)  # 보내지 않은 기능은 출처로 인정하지 않음


def test_empty_role_is_marked_for_the_model(post):
    _, judge = post(REPLY, {**BODY, "role": ""})
    assert "## 역할\n(비어 있음)" in judge.prompts[0]


@pytest.mark.parametrize("reply", [
    {"oneMinute": [line(" ")], "rest": [line("뒤")], "toConfirm": []},
    {"oneMinute": [line("앞")]},
    {"oneMinute": "앞", "rest": "뒤", "toConfirm": []},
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


def test_story_is_sent_and_can_be_a_source(post):
    story = "동시에 두 명이 들어오는 문제를 트랜잭션으로 막았습니다."
    reply = {**REPLY, "rest": [line(story, "어려웠던 점에 미리 답합니다.", ["문제"])]}
    response, judge = post(reply, {**BODY, "story": story})
    assert f"## 문제와 해결\n{story}" in judge.prompts[0]
    last = response.json()["threeMinute"][-1]
    assert (last["sources"], last["traced"]) == (["내가 적은 문제·해결"], True)


def test_empty_story_is_marked_for_the_model(post):
    _, judge = post(REPLY)
    assert "## 문제와 해결\n(비어 있음)" in judge.prompts[0]


def test_too_long_story_is_rejected_without_calling_the_model(post):
    response, judge = post(REPLY, {**BODY, "story": "가" * 1001})
    assert response.status_code == 413 and judge.prompts == []
