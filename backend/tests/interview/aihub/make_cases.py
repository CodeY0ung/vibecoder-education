"""AI Hub 실제 면접 답변으로 판정 시험 사례를 만든다. 자동 테스트가 아니다. 윤성혜 담당

    cd backend
    python -m tests.interview.aihub.make_cases --count 100
    LLM_PROVIDER=claude-cli python -m tests.interview.judge_eval.run --file data/aihub/cases.jsonl

사례 두 가지(실제 사람처럼 "음, 그러니까" 하고 길게 돌려 말하는 답변에서 판정이 버티는지 본다):
  real  : 답변 + 그 답변의 요약 첫 문장을 핵심으로 → 짚음(used)이어야 한다
  other : 같은 답변 + 다른 질문에 대한 다른 사람 답변의 요약을 핵심으로 → 짚지 않음이어야 한다
요약은 AI Hub가 단 것이라 완벽하지 않다. 틀린 판정은 --show-wrong으로 눈으로 확인한다.
결과 파일은 backend/data/aihub/(커밋 제외)에만 쓴다. 원문을 저장소에 넣지 않는다.
"""
import argparse
import json
import random
import re

from tests.interview.aihub.load import OUT_DIR, Record, data_dir, records

MAX_LABEL = 80


def point_of(record: Record) -> str:
    """요약의 첫 문장을 핵심으로 쓴다. 없으면 빈 문자열."""
    first = re.split(r"(?<=[.!?。])\s+|\n", record.summary.strip())[0].strip()
    return first[:MAX_LABEL].rstrip()


def build(found: list[Record], count: int, seed: int = 7) -> list[dict]:
    usable = [r for r in found if point_of(r) and len(r.answer) >= 40]
    rng = random.Random(seed)
    rng.shuffle(usable)
    picked = usable[:count]
    made = []
    for n, record in enumerate(picked):
        made.append({"label": point_of(record), "question": record.question, "answer": record.answer,
                     "expected": "used", "kind": "real"})
        others = [r for r in usable if r.question != record.question]
        if others:
            other = others[(n * 31 + 11) % len(others)]
            made.append({"label": point_of(other), "question": record.question, "answer": record.answer,
                         "expected": "notUsed", "kind": "other"})
    return made


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", help="데이터 폴더 (기본 ~/Datasets/aihub-interview)")
    parser.add_argument("--occupation", default="ICT")
    parser.add_argument("--count", type=int, default=100, help="고를 답변 수 (사례는 그 두 배)")
    args = parser.parse_args()
    found = records(data_dir(args.dir), args.occupation)
    made = build(found, args.count)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / "cases.jsonl"
    out.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in made), encoding="utf-8")
    print(f"{args.occupation} 답변 {len(found)}개 중 {len(made) // 2}개로 사례 {len(made)}건 → {out}")


if __name__ == "__main__":
    main()
