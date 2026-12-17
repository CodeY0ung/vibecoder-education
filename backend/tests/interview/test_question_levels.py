"""질문 난이도: 모델이 적은 level을 읽고, 면접 항목은 기본·심화·압박이 고루 섞이게 고른다."""
import asyncio

from apps.analysis.adapter.inbound.question_schemas import QuestionSchema
from apps.analysis.app import question_prompts as prompts
from apps.analysis.app.question_builder import QuestionBuilder
from apps.analysis.domain import questions as rules

POINT = {"label": "핵심", "why": "이유", "follow": "꼬리", "keywords": ["잠금"]}


def made(levels):
    return {"questions": [
        {"q": f"질문 {n}?", "level": level, "weak": "얕은 답", "strong": "좋은 답", "followUp": "",
         "points": [POINT, {**POINT, "label": "둘째"}]}
        for n, level in enumerate(levels, 1)
    ]}


def build(reply, count, picks):
    async def ask(feature, system, prompt, schema, effort, parse, again=None):
        return parse(reply)
    return asyncio.run(QuestionBuilder(ask).make("join", ("join",), "설명", count, picks, ()))


def test_levels_are_read_and_odd_values_become_two():
    questions, _ = build(made([1, "어려움", 3, 7]), 4, 1)
    assert [q.level for q in questions] == [1, 2, 3, 2]
    assert QuestionSchema.model_validate(questions[0], from_attributes=True).model_dump(by_alias=True)["level"] == 1


def test_interview_items_follow_the_wanted_levels():
    # join은 심화, 압박 순서로 고른다
    assert rules.wanted_levels("join", 2) == (2, 3)
    _, items = build(made([3, 1, 1, 2]), 4, 2)
    assert [item.question_id for item in items] == ["join-q4", "join-q1"]


def test_missing_level_is_filled_with_another():
    _, items = build(made([3, 3]), 2, 2)
    assert [item.question_id for item in items] == ["join-q1", "join-q2"]


def test_wanted_levels_start_differently_per_feature():
    # 기능마다 1개씩 고르므로, 기능에 따라 시작 난이도가 달라야 기본 질문도 섞인다
    starts = {rules.wanted_levels(node, 1)[0] for node in ("root", "join", "auth", "group", "list", "profile")}
    assert starts == {1, 2, 3}
    assert set(rules.wanted_levels("root", 3)) == {1, 2, 3}


def test_prompt_tells_the_wanted_levels():
    seen = {}

    async def ask(feature, system, prompt, schema, effort, parse, again=None):
        seen["prompt"], seen["system"] = prompt, system
        return parse(made([1, 2, 3]))
    asyncio.run(QuestionBuilder(ask).make("join", ("join",), "설명", 3, 2, ()))
    assert "처음 2개 (난이도: 심화, 압박)" in seen["prompt"]
    assert "level 2나 3에서 고른다" not in seen["system"]


def test_basic_questions_are_used_when_there_is_nothing_harder():
    _, items = build(made([1, 1]), 2, 2)
    assert [item.question_id for item in items] == ["join-q1", "join-q2"]


def test_schema_asks_for_a_level():
    assert "level" in prompts.QUESTION_SCHEMA["properties"]["questions"]["items"]["required"]


def test_question_prompt_asks_for_distinct_topics_and_code_names():
    """이우영 님 회신(12-15): 다른 기능과 겹치는 주제를 피하고, strong에 코드 이름을 넣어 근거가 붙게 한다."""
    system = prompts.QUESTION_SYSTEM
    assert "다른 기능" in system and "같은 주제" in system
    assert "strong에는" in system and "원문 그대로" in system


def test_question_prompt_sets_interviewer_tone():
    """실제 면접 질문 통계(AI Hub ICT, 중앙값 64자, 정중한 끝맺음)에 맞춘 말투. 예시는 새로 쓴 문장이다."""
    system = prompts.QUESTION_SYSTEM
    assert "70자 안팎" in system and "정중하게" in system
