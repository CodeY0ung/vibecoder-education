"""실제 모델로 면접 판정 정확도를 잰다. 자동 테스트가 아니며 LLM을 부른다.

    cd backend
    LLM_PROVIDER=anthropic LLM_API_KEY=... python -m tests.interview.judge_eval.run
    (개발 중에는 LLM_PROVIDER=claude-cli)

기준(docs/specs/ai.md): 안 쓴 것을 사용함으로 판정 2% 이하, 판정 시간 95%가 15초 이내.
결과 요약만 출력한다. 기본 시험 묶음은 지어낸 답변이라 개인정보가 없다.
--file로 AI Hub 실제 답변 사례(tests/interview/aihub/make_cases.py가 만든 jsonl)를 줄 수 있다.
"""
import argparse
import asyncio
import json
import time
from pathlib import Path

from apps.interview.adapter.outbound.core_judge import CoreJudge
from apps.interview.app.evaluate_service import EvaluateService
from apps.interview.domain import evaluation as rules
from core.llm import build_llm
from tests.interview.judge_eval.cases import Case, cases
from tests.interview.judge_eval.spoken import spoken_cases


async def judge_all(selected: list[Case], parallel: int) -> list[dict]:
    service = EvaluateService(CoreJudge(build_llm()))
    service._rate = rules.RateLimit(limit=10_000)  # 시험에서는 요청 한도를 두지 않는다
    gate = asyncio.Semaphore(parallel)

    async def one(n: int, case: Case) -> dict:
        async with gate:
            started = time.monotonic()
            try:
                result = await service.evaluate(
                    case.question, [rules.Point(case.label, "이 질문의 핵심")], case.answer, [], client=f"eval-{n}",
                )
                got = result.results[0]
                verdict, hit = got.verdict, got.hit
            except rules.EvaluationError:
                verdict, hit = "error", False
            return {"kind": case.kind, "expected": case.expected, "verdict": verdict, "hit": hit,
                    "seconds": time.monotonic() - started, "answer": case.answer, "label": case.label}

    return await asyncio.gather(*(one(n, c) for n, c in enumerate(selected)))


def summary(rows: list[dict]) -> dict:
    def rate(kind: str, test) -> str:
        part = [r for r in rows if r["kind"] == kind]
        bad = sum(1 for r in part if test(r))
        return f"{bad}/{len(part)} ({bad / len(part):.1%})" if part else "-"

    seconds = sorted(r["seconds"] for r in rows)
    return {
        "안 했다는 답변을 짚음으로 판정 (기준 2% 이하)": rate("negation", lambda r: r["hit"]),
        "했다는 답변을 놓침": rate("did", lambda r: not r["hit"]),
        "다른 말로 한 답변을 놓침": rate("paraphrase", lambda r: not r["hit"]),
        "낱말만 말한 답변을 짚음으로 판정": rate("mentioned", lambda r: r["hit"]),
        "말하듯 한 답변을 놓침": rate("spoken", lambda r: not r["hit"]),
        "'~것 같습니다'로 맺은 답변을 놓침": rate("hedged", lambda r: not r["hit"]),
        "하려다 못 한 것을 짚음으로 판정": rate("plan", lambda r: r["hit"]),
        "일반론만 한 답변을 짚음으로 판정": rate("vague", lambda r: r["hit"]),
        "질문 되풀이를 짚음으로 판정": rate("restate", lambda r: r["hit"]),
        "해 본 적 없다를 짚음으로 판정": rate("never", lambda r: r["hit"]),
        "실제 답변에서 그 답의 핵심을 놓침": rate("real", lambda r: not r["hit"]),
        "실제 답변에서 다른 답의 핵심을 짚음으로 판정": rate("other", lambda r: r["hit"]),
        "오류": sum(1 for r in rows if r["verdict"] == "error"),
        "판정 시간 95% (초, 기준 15)": round(seconds[int(len(seconds) * 0.95) - 1], 1) if seconds else None,
    }


def load(path: Path) -> list[Case]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [Case(**json.loads(line)) for line in lines if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="앞에서부터 이 수만큼만 (0이면 전부)")
    parser.add_argument("--parallel", type=int, default=4)
    parser.add_argument("--set", choices=["basic", "spoken", "all"], default="basic",
                        help="basic: 기본 175건, spoken: 말하듯 한 답변 150건")
    parser.add_argument("--file", help="사례 jsonl (없으면 기본 175건)")
    parser.add_argument("--show-wrong", action="store_true", help="틀린 경우의 답변을 함께 출력")
    args = parser.parse_args()
    sets = {"basic": cases, "spoken": spoken_cases, "all": lambda: cases() + spoken_cases()}
    made = load(Path(args.file)) if args.file else sets[args.set]()
    selected = made[: args.limit or None]
    rows = asyncio.run(judge_all(selected, args.parallel))
    print(json.dumps(summary(rows), ensure_ascii=False, indent=2))
    if args.show_wrong:
        for r in rows:
            wrong = r["hit"] if r["expected"] != "used" else not r["hit"]
            if wrong:
                print(f"- [{r['kind']}] {r['label']}: {r['answer']} → {r['verdict']}")


if __name__ == "__main__":
    main()
