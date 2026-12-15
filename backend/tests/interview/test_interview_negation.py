"""부정문 시험: 하지 않았다고 말한 인용문은 '짚음'이 될 수 없다 (docs/specs/ai.md A9, 모델 시험 기준).

같은 핵심을 두고 했다는 문장과 안 했다는 문장을 짝으로 둔다. 모델이 둘 다 used라고 해도
코드가 안 했다는 쪽을 notUsed로 바꾸는지 본다.
"""
import pytest

from apps.interview.domain.evaluation import Point, evaluation, negated

PAIRS = [
    ("행 잠금", "행 잠금을 걸어서 한 명씩만 통과시켰습니다.", "행 잠금은 안 썼어요."),
    ("트랜잭션", "트랜잭션으로 묶어서 저장했습니다.", "트랜잭션은 안 썼습니다."),
    ("재시도", "실패하면 세 번까지 재시도합니다.", "재시도는 따로 안 만들었어요."),
    ("해시", "비밀번호는 bcrypt로 해시해서 저장합니다.", "비밀번호 해시는 하지 않았습니다."),
    ("토큰 만료", "토큰 만료 시간을 30분으로 두었습니다.", "토큰 만료는 신경 쓰지 않았어요."),
    ("N+1", "목록을 가져올 때 include로 한 번에 조회했습니다.", "N+1 문제는 잘 모르겠습니다."),
    ("서버 검증", "서버에서 zod 스키마로 다시 검증합니다.", "서버 검증은 필요 없다고 생각했어요."),
    ("캐시", "캐시에 5분 동안 담아 둡니다.", "캐시는 못 넣었어요."),
    ("인덱스", "인덱스를 이메일 칸에 걸었습니다.", "인덱스는 몰라서 안 걸었습니다."),
    ("요청 제한", "요청 수를 분당 60번으로 제한합니다.", "요청 제한은 두지 않았습니다."),
    ("웹소켓", "웹소켓으로 바로 알려 줍니다.", "웹소켓은 안 쓰고 새로고침해야 보여요."),
    ("transaction", "We lock the row before checking the limit.", "We didn't use a transaction."),
    ("retry", "I added a retry with backoff.", "I never added retries."),
    ("업로드 크기", "업로드 크기를 10MB로 막았습니다.", "업로드 크기는 따로 안 막았어요."),
    ("세션 무효화", "세션을 DB에 저장해서 바로 끊을 수 있습니다.", "세션 무효화는 모릅니다."),
]
# 부정 낱말이 있어도 그 핵심은 했다고 말하는 문장
STILL_USED = [
    ("행 잠금", "두 명이 동시에 통과하지 않도록 행 잠금을 걸었습니다."),
    ("행 잠금", "트랜잭션은 안 썼지만 행 잠금을 걸어서 막았습니다."),
    ("서버 검증", "검증하지 않으면 잘못된 값이 들어오니까 서버에서 다시 확인합니다."),
    ("유일 인덱스", "중복이 생기지 않게 이메일에 유일 인덱스를 걸었습니다."),
    ("해시", "안전하게 bcrypt로 해시했습니다."),
    ("재시도", "실패해도 사용자가 모르게 다시 시도합니다."),
]


@pytest.mark.parametrize("label, did, did_not", PAIRS)
def test_pairs(label, did, did_not):
    assert not negated(did, label)
    assert negated(did_not, label)


@pytest.mark.parametrize("label, sentence", STILL_USED)
def test_negative_words_inside_a_positive_sentence(label, sentence):
    assert not negated(sentence, label)


def test_negation_rate_over_all_pairs_is_recorded():
    """안 쓴 것을 사용함으로 판정한 비율. 시험 기준은 2% 이하."""
    wrong = 0
    for label, _, did_not in PAIRS:
        point = (Point(label, "이유"),)
        raw = {"results": [{"verdict": "used", "quote": did_not, "reason": "설명함", "evidence": []}],
               "followUpPoint": 0, "followUp": ""}
        wrong += evaluation(raw, point, did_not, ()).results[0].hit
    assert wrong / len(PAIRS) <= 0.02
