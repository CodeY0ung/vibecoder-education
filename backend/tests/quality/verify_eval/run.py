"""실제 모델로 근거 판정 정확도를 잰다. 자동 테스트가 아니며 LLM을 부른다.

    cd backend
    python -m tests.quality.verify_eval.run            (.env의 LLM_PROVIDER를 따른다)
    python -m tests.quality.verify_eval.run --repeat 3 --show-wrong

분석할 때와 같이 단계 8개씩 묶어 한 번에 판정한다(MapBuilder._verify를 그대로 쓴다).
기준(docs/specs/ai.md): 잘못 붙인 근거(swapped) 20개는 전부 거부한다.
"""
import argparse
import asyncio
import json
import random

from apps.analysis.app.llm_gateway import LlmGateway
from apps.analysis.app.map_builder import PROVEN, MapBuilder
from apps.analysis.dependencies import CLI_PARALLEL, build_llm_client
from apps.analysis.domain import map as rules
from apps.analysis.domain.limits import Limits
from core.config import get_settings
from tests.quality.verify_eval.cases import Case, cases

BATCH = 8  # 분석에서 기능 하나의 단계 수와 비슷하게


def step(n: int, case: Case) -> rules.MapNode:
    code = rules.CodeBlock(case.path, 1, case.code, (rules.Note(1, 1, "-", "-"),))
    return rules.MapNode(f"s{n}", f"s{n}", "", case.summary, "", rules.Position(50, 50), code=code)


async def judge_all(selected: list[Case], seed: int) -> list[dict]:
    limits = Limits()
    parallel = CLI_PARALLEL if get_settings().llm_provider == "claude-cli" else limits.llm_parallel
    builder = MapBuilder(LlmGateway(build_llm_client(), limits.llm_input_chars, parallel, limits.llm_seconds))
    order = list(enumerate(selected))
    random.Random(seed).shuffle(order)  # 한 묶음에 여러 종류가 섞이게
    batches = [order[i:i + BATCH] for i in range(0, len(order), BATCH)]

    async def one(batch: list[tuple[int, Case]]) -> list[dict]:
        steps = tuple(step(n, case) for n, case in batch)
        corpus = "\n".join(case.code for _, case in batch)
        verdicts = await builder._verify(steps, corpus)
        return [
            {"kind": case.kind, "expected": case.expected, "verdict": verdicts.get(f"s{n}", "unknown"),
             "path": case.path, "summary": case.summary}
            for n, case in batch
        ]

    found = await asyncio.gather(*(one(b) for b in batches))
    return [row for rows in found for row in rows]


def summary(rows: list[dict]) -> dict:
    def share(kind: str, accepted: bool) -> str:
        part = [r for r in rows if r["kind"] == kind]
        hit = sum(1 for r in part if (r["verdict"] == PROVEN) == accepted)
        return f"{hit}/{len(part)} ({hit / len(part):.0%})" if part else "-"

    return {
        "맞는 설명을 인정": share("right", True),
        "잘못 붙인 근거를 거부 (기준 전부)": share("swapped", False),
        "코드와 다른 설명을 거부": share("wrong", False),
        "보이지 않는 사실을 더한 설명을 거부": share("extra", False),
        "판정 실패": sum(1 for r in rows if r["verdict"] in ("verify_failed", "unjudged", "unknown")),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeat", type=int, default=1, help="묶음을 바꿔 이만큼 반복")
    parser.add_argument("--show-wrong", action="store_true", help="틀린 판정의 설명을 함께 출력")
    args = parser.parse_args()
    rows: list[dict] = []
    for seed in range(args.repeat):
        rows += asyncio.run(judge_all(cases(), seed))
    print(json.dumps(summary(rows), ensure_ascii=False, indent=2))
    if args.show_wrong:
        for r in rows:
            if (r["verdict"] == PROVEN) != r["expected"]:
                print(f"- [{r['kind']}] {r['path']}: {r['summary']} → {r['verdict']}")


if __name__ == "__main__":
    main()
