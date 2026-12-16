"""실제 면접 답변처럼 길게 말한 판정 시험 묶음. 모두 지어낸 문장이다. 윤성혜 담당

말투는 AI Hub 채용면접 ICT 답변 6,571개를 맥 안에서 센 통계(tests/interview/aihub/habits.py)를 따랐다.
AI Hub 원문은 한 문장도 옮기지 않았다.
  - 답변은 7문장 안팎, 400~500자. 문장 첫머리에 '어', '네', '그래서', '왜냐하면'이 자주 온다.
  - '~것 같습니다'(38%), '~고 생각합니다'(36%)는 말버릇이라 했다는 내용이 있으면 used다.
  - '하려고', '할 예정'처럼 아직 안 한 일은 used가 아니다.

주제 25개 × 6가지 = 150건
  spoken  : 추임새와 다른 이야기 사이에 핵심을 했다고 말함 → used
  hedged  : 핵심을 다른 말로 하고 '~것 같습니다'로 맺음 → used
  plan    : 하려고 했지만 못 함 → used가 아니어야
  vague   : 그 핵심은 말하지 않고 일반론만 길게 → used가 아니어야
  restate : 질문을 되풀이하고 상황에 따라 다르다고만 함 → used가 아니어야
  never   : '해 본 적이 없다'류로 안 했다고 말함 → used가 아니어야
"""
from tests.interview.judge_eval.cases import TOPICS, Case, _topic

OPEN = "어 네, 그 부분은 제가 직접 맡았던 부분이라 기억이 납니다. 처음에는 팀원들이랑 화면 흐름을 먼저 맞추고 기능을 나눴습니다."
CLOSE = ("왜냐하면 사용자가 늘어나면 이런 부분에서 문제가 생기기 쉽다고 생각했기 때문입니다. "
         "그래서 이제 비슷한 기능을 만들 때도 이 부분은 먼저 챙기는 편입니다. 좀 더 공부해서 더 잘 만들 수 있을 것 같습니다.")
GENERAL = ("그래서 저는 이런 부분은 항상 중요하다고 생각합니다. 서비스를 만들 때는 여러 가지 상황을 고려해야 하고, "
           "팀원들과 충분히 이야기해서 정하는 게 좋다고 생각합니다. 저도 그런 점을 늘 신경 쓰려고 하는 편입니다.")


def _object(noun: str) -> str:
    last = noun[-1]
    if "가" <= last <= "힣":
        return noun + ("을" if (ord(last) - 0xAC00) % 28 else "를")
    return noun + "을"


def _soft(sentence: str) -> str:
    """끝을 '~것 같습니다'로 바꾼다. '했습니다'→'했던 것 같습니다', '합니다'→'하는 것 같습니다'."""
    body = sentence.rstrip(". ")
    if body.endswith("습니다"):
        return body[:-3] + "던 것 같습니다."
    stem = body[:-2]  # '합니다'에서 '니다'를 뗀 '합'
    last = ord(stem[-1]) - 0xAC00
    if body.endswith("니다") and 0 <= last < 11172 and last % 28 == 17:  # 받침 ㅂ
        return stem[:-1] + chr(0xAC00 + last - 17) + "는 것 같습니다."
    return "아마 " + sentence


def spoken_cases() -> list[Case]:
    made = []
    for label, question, did, paraphrase, _ in TOPICS:
        made += [
            Case(label, question, f"{OPEN} 그 과정에서 일정이 좀 빠듯했는데, 어 그래도 이건 꼭 해야 한다고 봤습니다. {did} {CLOSE}",
                 "used", "spoken"),
            Case(label, question, f"{OPEN} 음 그때를 떠올려 보면, {_soft(paraphrase)} {CLOSE}", "used", "hedged"),
            Case(label, question, f"{OPEN} {_object(label)} 넣으려고 했는데 일정이 부족해서 결국 다음으로 미뤘습니다. {GENERAL}",
                 "notUsed", "plan"),
            Case(label, question, f"{OPEN} {GENERAL} 앞으로도 이런 자세로 개발하고 싶습니다.", "notUsed", "vague"),
            Case(label, question, f"{question.rstrip('?')}라고 물으시면, 음 그건 상황에 따라 다를 것 같습니다. {GENERAL}",
                 "notUsed", "restate"),
            Case(label, question, f"{OPEN} 다만 {_topic(label)} 아직 해 본 적이 없어서 그 부분은 따로 처리하지 못했습니다. {GENERAL}",
                 "notUsed", "never"),
        ]
    return made
