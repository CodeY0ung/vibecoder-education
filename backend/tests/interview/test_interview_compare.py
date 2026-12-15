"""[선택 이유]의 다른 방법 비교: 보낸 순서대로 받고, 카드에 없는 숫자는 보태지 않는다."""
import pytest
from fastapi.testclient import TestClient

from apps.interview.app.intro_service import IntroService
from apps.interview.app.ports.output import Judge
from apps.interview.dependencies import get_intro_service
from core.auth import CurrentUser, get_current_user
from main import app

CARD = {
    "name": "모임 참여 API", "summary": "정원이 남은 모임에 참여한다", "choice": "Serializable 트랜잭션",
    "reason": "동시에 눌러도 정원을 넘지 않게 한다",
    "alternatives": ["SELECT ... FOR UPDATE로 모임 행 잠그기", " 인원수 컬럼을 조건부로 증가시키기 "],
    "limit": "충돌하면 한쪽 트랜잭션이 실패합니다.",
}
GOOD = {"items": [
    {"whyMine": " 잠글 행을 따로 고르지 않아도 됩니다. ", "whenBetter": "충돌이 잦은 인기 모임에서는 행 잠금이 낫습니다."},
    {"whyMine": "참여 기록과 인원수가 함께 맞춰집니다.", "whenBetter": "인원수만 세면 되는 단순한 경우에 더 빠릅니다."},
]}


class Replies(Judge):
    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []

    async def ask(self, system, prompt, schema):
        self.prompts.append(prompt)
        return self.replies.pop(0)


@pytest.fixture
def post():
    def send(*replies, card=None):
        judge = Replies(*replies)
        app.dependency_overrides[get_intro_service] = lambda: IntroService(judge)
        app.dependency_overrides[get_current_user] = lambda: CurrentUser("tester")
        try:
            return TestClient(app).post("/api/interview/compare", json=card or CARD), judge
        finally:
            app.dependency_overrides.pop(get_intro_service, None)
            app.dependency_overrides.pop(get_current_user, None)
    return send


def test_each_alternative_gets_a_comparison_in_order(post):
    response, judge = post(GOOD)
    assert response.status_code == 200
    assert response.json() == {"comparisons": [
        {"alternative": "SELECT ... FOR UPDATE로 모임 행 잠그기", "whyMine": "잠글 행을 따로 고르지 않아도 됩니다.",
         "whenBetter": "충돌이 잦은 인기 모임에서는 행 잠금이 낫습니다."},
        {"alternative": "인원수 컬럼을 조건부로 증가시키기", "whyMine": "참여 기록과 인원수가 함께 맞춰집니다.",
         "whenBetter": "인원수만 세면 되는 단순한 경우에 더 빠릅니다."},
    ]}
    assert "1. SELECT ... FOR UPDATE로 모임 행 잠그기\n2. 인원수 컬럼을 조건부로 증가시키기" in judge.prompts[0]
    assert "모임 참여 API" in judge.prompts[0] and "Serializable 트랜잭션" in judge.prompts[0]


def test_made_up_numbers_are_retried_once(post):
    made_up = {"items": [GOOD["items"][0], {"whyMine": "처리량이 30% 높습니다.", "whenBetter": "단순할 때"}]}
    response, judge = post(made_up, GOOD)
    assert response.status_code == 200 and len(judge.prompts) == 2


def test_made_up_numbers_twice_is_a_502(post):
    made_up = {"items": [GOOD["items"][0], {"whyMine": "10배 빠릅니다.", "whenBetter": "단순할 때"}]}
    response, judge = post(made_up, made_up)
    assert response.status_code == 502 and len(judge.prompts) == 2


def test_numbers_on_the_card_are_allowed(post):
    card = {**CARD, "limit": "충돌하면 3번까지 다시 시도합니다."}
    reply = {"items": [GOOD["items"][0], {"whyMine": "3번 안에 대부분 성공합니다.", "whenBetter": "단순할 때"}]}
    assert post(reply, card=card)[0].status_code == 200


@pytest.mark.parametrize("reply", [
    {"items": GOOD["items"][:1]},
    {"items": [GOOD["items"][0], {"whyMine": " ", "whenBetter": "단순할 때"}]},
    {"items": [GOOD["items"][0], {"whyMine": "나음"}]},
    {"wrong": []},
])
def test_unusable_replies_are_a_502(post, reply):
    response, judge = post(reply)
    assert response.status_code == 502 and len(judge.prompts) == 1


@pytest.mark.parametrize("card, status", [
    ({**CARD, "alternatives": []}, 422),
    ({**CARD, "alternatives": [" "]}, 422),
    ({**CARD, "alternatives": [f"방법 {i}" for i in range(6)]}, 413),
    ({**CARD, "summary": "가" * 3_000}, 413),
])
def test_bad_cards_are_refused_before_asking(post, card, status):
    response, judge = post(card=card)
    assert response.status_code == status and judge.prompts == []
