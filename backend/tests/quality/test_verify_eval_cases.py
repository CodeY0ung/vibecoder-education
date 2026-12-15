"""근거 판정 시험 묶음의 모양. 실제 모델은 부르지 않는다."""
from apps.analysis.domain import map as rules
from tests.quality.verify_eval.cases import cases


def test_there_are_twenty_swapped_evidences():
    made = cases()
    assert sum(1 for c in made if c.kind == "swapped") == 20
    assert len(made) == 80


def test_right_descriptions_pass_the_name_check():
    """맞는 설명이 이름 검사에서 떨어지면 판정 모델을 재는 것이 아니게 된다."""
    for case in cases():
        if case.kind == "right":
            missing = [n for n in rules.code_names(case.summary) if n.removesuffix("()") not in case.code]
            assert not missing, (case.path, missing)


def test_codes_fit_in_one_step():
    assert all(c.code.count("\n") < rules.MAX_CODE_LINES for c in cases())
