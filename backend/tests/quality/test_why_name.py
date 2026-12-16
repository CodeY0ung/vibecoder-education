"""선택 이유의 방법 이름(why.name). 2026-12-16 윤성혜가 추가하고 이우영 님께 알림."""
from apps.analysis.adapter.inbound.map_schemas import WhySchema
from apps.analysis.app import map_prompts as prompts
from apps.analysis.domain import map as rules


def test_prompt_asks_for_a_short_method_name():
    assert "name" in prompts._WHY["required"]
    assert "why.name" in prompts.FEATURE_SYSTEM


def test_old_results_without_a_name_still_load():
    why = rules.Why(choice="좋은 점", alternative="대안", limit="한계")
    assert why.name == ""
    assert WhySchema.model_validate(why, from_attributes=True).model_dump(by_alias=True)["name"] == ""


def test_name_is_sent_to_the_screen():
    why = rules.Why(choice="좋은 점", alternative="대안", limit="한계", name="Serializable 트랜잭션")
    assert WhySchema.model_validate(why, from_attributes=True).model_dump(by_alias=True)["name"] == "Serializable 트랜잭션"
