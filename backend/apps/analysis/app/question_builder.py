"""면접 질문과 면접 항목 만들기. 4번 면접 담당 파일이다.

지도 만들기(map_builder)가 기능 설명을 만들 때 함께 부른다. LLM 호출과 재시도는 지도 만들기의 것을 받아 쓴다.
"""
from collections.abc import Awaitable, Callable
from typing import Any

from apps.analysis.app import question_prompts as prompts
from apps.analysis.domain import questions as rules

Ask = Callable[..., Awaitable[Any]]


class QuestionBuilder:
    def __init__(self, ask: Ask) -> None:
        self._ask = ask

    async def make(
        self, node: str, path: tuple[str, ...], about: str, count: int, picks: int, made: tuple[str, ...]
    ) -> tuple[tuple[rules.Question, ...], tuple[rules.InterviewItem, ...]]:
        """질문 count개와, 그중 처음 picks개의 면접 항목."""
        taken = {rules.same_question(q) for q in made}

        def parse(data: dict[str, Any]) -> tuple[tuple[rules.Question, ...], tuple[rules.InterviewItem, ...]]:
            questions: list[rules.Question] = []
            ready: list[tuple[rules.Question, rules.InterviewItem]] = []  # 면접 항목이 될 수 있는 질문
            seen = set(taken)
            for raw in data["questions"]:
                texts = [raw["q"].strip(), raw["weak"].strip(), raw["strong"].strip()]
                same = rules.same_question(texts[0])
                if not all(texts) or same in seen or len(questions) == count:
                    continue
                seen.add(same)
                question = rules.Question(
                    f"{node}-q{len(questions) + 1}", *texts, raw["followUp"].strip() or None,
                    level=rules.level(raw.get("level")),
                )
                questions.append(question)
                points = tuple(
                    rules.Point(p["label"].strip(), p["why"].strip(), p["follow"].strip(), rules.keywords(p["keywords"]))
                    for p in raw["points"]
                )
                points = tuple(p for p in points if p.label and p.why and p.follow and p.keywords)[:3]
                if len(points) >= 2:
                    ready.append((question, rules.InterviewItem(question.id, path, points)))
            if len(questions) < count:
                raise ValueError(f"서로 다른 질문이 {count}개보다 적음")
            if len(ready) < picks:
                raise ValueError(f"points가 2~3개인 질문이 {picks}개보다 적음")
            # 면접 항목은 기본·심화·압박이 번갈아 나오게 고른다. 원하는 난이도가 없으면 다른 난이도로 채운다
            return tuple(questions), tuple(item for _, item in rules.mix_levels(ready, wanted)[:picks])

        wanted = rules.wanted_levels(node, picks)
        listed = "\n".join(f"- {q}" for q in made) or "(없음)"
        levels = ", ".join(rules.LEVEL_NAMES[level] for level in wanted)
        prompt = (
            f"질문 수: {count}\npoints를 채울 질문: 처음 {picks}개 (난이도: {levels or '없음'})\n\n{about}\n\n## 이미 만든 질문\n{listed}"
        )
        return await self._ask(
            "questions", prompts.QUESTION_SYSTEM, prompt, prompts.QUESTION_SCHEMA, "medium", parse, again="medium"
        )
