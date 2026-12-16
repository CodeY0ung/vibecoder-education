"""AI Hub 면접 질문의 말투를 훑어본다. 자동 테스트가 아니다. 윤성혜 담당

    cd backend
    python -m tests.interview.aihub.style

질문 지시문(QUESTION_SYSTEM)에 넣을 예시는 이 결과를 보고 사람이 새로 쓴다. 원문을 옮기지 않는다.
결과는 backend/data/aihub/questions.txt(커밋 제외)에만 쓴다.
"""
import argparse
import re
import statistics
from collections import Counter

from tests.interview.aihub.load import OUT_DIR, data_dir, records

# 질문이 무엇을 묻는지 대강 나누는 낱말
ASKS = {
    "경험": ("경험", "했던", "해 본", "해본", "사례"),
    "이유": ("왜", "이유", "까닭"),
    "방법": ("어떻게", "방법", "방식"),
    "어려움": ("어려", "힘들", "문제", "갈등", "실패"),
    "비교": ("차이", "비교", "장단점", "장점", "단점"),
    "다음": ("앞으로", "입사 후", "계획", "목표"),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir")
    parser.add_argument("--occupation", default="ICT")
    args = parser.parse_args()
    found = records(data_dir(args.dir), args.occupation)
    questions = Counter(r.question for r in found)
    lengths = [len(q) for q in questions]
    kinds = Counter(k for q in questions for k, words in ASKS.items() if any(w in q for w in words))
    endings = Counter(re.sub(r"\s+", " ", q.strip())[-6:] for q in questions)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / "questions.txt"
    out.write_text("\n".join(f"{n}\t{q}" for q, n in questions.most_common()), encoding="utf-8")
    print(f"{args.occupation} 질문 {len(questions)}종(답변 {len(found)}개)")
    if lengths:
        print(f"질문 길이(글자) 중앙값 {statistics.median(lengths):.0f}, 90% {sorted(lengths)[int(len(lengths) * 0.9) - 1]}")
    print("묻는 것:", ", ".join(f"{k} {n}" for k, n in kinds.most_common()))
    print("자주 쓰는 끝맺음:", ", ".join(f"'{e}' {n}" for e, n in endings.most_common(8)))
    print(f"질문 전체 → {out}")


if __name__ == "__main__":
    main()
