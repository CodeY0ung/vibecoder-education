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


def test_spoken_set_is_long_and_the_code_guard_only_catches_never():
    """말하듯 한 묶음(지어낸 문장). 코드 거르기는 '해 본 적이 없다'만 잡고, 했다는 답변은 건드리지 않는다."""
    from tests.interview.judge_eval.spoken import spoken_cases

    made = spoken_cases()
    assert len(made) == 150
    for case in made:
        if case.kind in ("spoken", "hedged"):
            assert not negated(case.answer, case.label), case.answer
        if case.kind == "never":
            assert negated(case.answer, case.label), case.answer
    assert all(case.answer.endswith("같습니다.") or "같습니다." in case.answer for case in made if case.kind == "hedged")


def test_prompt_examples_are_not_test_answers():
    """판정 지시문의 예시 문장이 시험 문항과 같으면 점수가 부풀려진다."""
    import re

    from apps.interview.app.evaluate_service import SYSTEM
    from tests.interview.judge_eval.spoken import spoken_cases

    examples = re.findall(r"'([^']{12,})'", SYSTEM)
    answers = [c.answer for c in cases() + spoken_cases()]
    assert examples
    for example in examples:
        assert not any(example in answer for answer in answers), example
