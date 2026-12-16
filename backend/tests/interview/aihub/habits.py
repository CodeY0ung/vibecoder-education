"""AI Hub 실제 면접 답변의 말버릇을 센다. 원문은 출력하지 않고 숫자와 짧은 표현만 낸다. 윤성혜 담당

    cd backend
    python -m tests.interview.aihub.habits

판정 지시문 규칙과 지어낸 시험 답변(judge_eval/spoken.py)의 말투를 정할 때 쓴다.
원문을 모델에 보내지 않는다(AI Hub 정책: 국외 반출·제3자 제공 금지). 결과는 backend/data/aihub/habits.json에만 쓴다.
"""
import argparse
import json
import re
import statistics
from collections import Counter

from apps.interview.domain.evaluation import _NEGATION
from tests.interview.aihub.load import OUT_DIR, data_dir, records

FILLERS = ["음", "어", "아", "그", "저", "그러니까", "약간", "뭔가", "이제", "좀", "사실", "일단", "그냥", "막", "진짜", "정말"]
HEDGES = ["것 같습니다", "것 같아요", "것 같고", "아마", "생각합니다", "생각했습니다", "하려고", "해 보려고", "할 예정", "했으면",
          "싶습니다", "편입니다", "정도"]
NEGATIONS = ["하지 못했", "못 했", "못했", "적이 없", "본 적이", "경험이 없", "부족했", "아직", "없었", "않았", "안 했", "모르"]
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")


def per100(texts: list[str], phrase: str) -> float:
    return round(100 * sum(1 for t in texts if phrase in t) / len(texts), 1)


def first_words(texts: list[str]) -> Counter:
    """문장 첫 낱말(4글자 이하)만 센다. 추임새가 주로 여기 온다."""
    found = Counter()
    for text in texts:
        for sentence in SENTENCE.split(text):
            words = sentence.split()
            if words and len(words[0]) <= 4:
                found[words[0].strip(",.")] += 1
    return found


def endings(texts: list[str]) -> Counter:
    found = Counter()
    for text in texts:
        for sentence in SENTENCE.split(text):
            words = sentence.strip().split()
            if len(words) >= 2:
                found[" ".join(words[-2:])[-8:]] += 1
    return found


def restates(question: str, answer: str) -> bool:
    """답변 첫 문장이 질문의 낱말을 절반 넘게 되풀이하면 True."""
    asked = {w for w in question.split() if len(w) >= 2}
    first = set(SENTENCE.split(answer.strip())[0].split())
    return bool(asked) and len(asked & first) / len(asked) > 0.5


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir")
    parser.add_argument("--occupation", default="ICT")
    args = parser.parse_args()
    found = records(data_dir(args.dir), args.occupation)
    answers = [r.answer for r in found]
    lengths = sorted(len(a) for a in answers)
    sentences = [len([s for s in SENTENCE.split(a) if s.strip()]) for a in answers]
    caught = [a for a in answers if _NEGATION.search(a)]
    result = {
        "답변 수": len(answers),
        "답변 길이(글자) 중앙값·90%": [statistics.median(lengths), lengths[int(len(lengths) * 0.9) - 1]],
        "답변 문장 수 중앙값": statistics.median(sentences),
        "추임새 (답변 100개 중 나온 수)": {w: per100([" " + a + " " for a in answers], f" {w} ") for w in FILLERS},
        "흐린 말 (답변 100개 중)": {w: per100(answers, w) for w in HEDGES},
        "안 했다는 말 (답변 100개 중)": {w: per100(answers, w) for w in NEGATIONS},
        "지금 부정문 거르기에 걸리는 답변 비율": per100(["x" if a in caught else "" for a in answers], "x"),
        "첫 문장이 질문을 되풀이하는 비율": round(100 * sum(restates(r.question, r.answer) for r in found) / len(found), 1),
        "문장 첫 낱말 상위 20": first_words(answers).most_common(20),
        "문장 끝 상위 20": endings(answers).most_common(20),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "habits.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
