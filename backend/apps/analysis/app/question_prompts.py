"""면접 질문을 만들 때의 지시문과 결과 스키마. 4번 면접 담당 파일이다."""
from apps.analysis.app.map_prompts import _READER, _RULES, _TEXT, _array, _object

QUESTION_SYSTEM = (
    f"너는 개발자 면접관이 이 프로젝트를 만든 사람에게 물을 질문과 답변 예시를 만든다. {_READER} {_RULES}\n"
    "- 질문은 이 프로젝트의 코드에서 확인한 동작, 선택, 약점을 묻는다. 아래 설명에 나온 구체적인 내용"
    "(무엇을 언제 확인하는지, 어디에 저장하는지, 실패하면 어떻게 되는지)을 질문에 넣는다.\n"
    "- 어느 프로젝트에나 할 수 있는 질문(예: '어려웠던 점은 무엇인가요', 'REST가 무엇인가요')은 만들지 않는다.\n"
    "- 질문마다 다른 것을 묻는다: 동작 원리, 이렇게 만든 이유와 다른 방법, 실패와 예외, 한계와 개선.\n"
    "- q: 면접관이 말하듯 한 문장. 파일명과 함수명을 쓰지 않는다.\n"
    "- weak: 흔히 나오는 얕은 답변 한 문장. strong: 현업자가 납득하는 답변 2~3문장, 본인이 말하는 투('~했습니다'). "
    "아래 설명에 있는 사실만 쓴다.\n"
    "- followUp: 좋은 답변 뒤에 이어서 물을 질문 한 문장.\n"
    "- points: 그 질문의 답변에서 꼭 짚어야 하는 핵심 2~3개. label은 핵심(20자 이하), why는 왜 짚어야 하는지 한 문장, "
    "follow는 그 핵심이 빠졌을 때 묻는 질문 한 문장, keywords는 답변에 그 핵심이 들어 있으면 나올 낱말 2~4개"
    "(한 낱말씩 짧게, 예: '해시', 'jwt', '만료'. 여러 낱말을 붙여 쓰지 않는다. 한국어 표현과 영어 표현을 섞는다).\n"
    "- 질문 수와 points를 채울 질문 수는 아래에 적힌 대로 지킨다. 나머지 질문의 points는 빈 배열이다.\n"
    "- '이미 만든 질문'과 같은 것을 묻지 않는다."
)
_POINT = _object(label=_TEXT, why=_TEXT, follow=_TEXT, keywords=_array(_TEXT))
QUESTION_SCHEMA = _object(
    questions=_array(_object(q=_TEXT, weak=_TEXT, strong=_TEXT, followUp=_TEXT, points=_array(_POINT)))
)
