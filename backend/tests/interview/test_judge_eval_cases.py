"""판정 정확도 시험 묶음의 모양. 실제 모델은 부르지 않는다."""
from apps.interview.domain.evaluation import negated
from tests.interview.judge_eval.cases import cases


def test_there_are_one_hundred_negative_pairs():
    made = cases()
    assert sum(1 for c in made if c.kind == "negation") == 100
    assert len(made) == 175


def test_code_guard_catches_every_negative_answer_and_no_positive_one():
    """모델이 모두 used라고 해도, 코드가 안 했다는 답변을 걸러 내는지."""
    for case in cases():
        assert negated(case.answer, case.label) == (case.kind == "negation"), case.answer
