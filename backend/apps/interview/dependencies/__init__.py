from functools import lru_cache

from apps.interview.adapter.outbound.core_judge import CoreJudge
from apps.interview.app.evaluate_service import EvaluateService
from apps.interview.app.intro_service import IntroService
from core.llm import build_llm


@lru_cache(maxsize=1)
def get_evaluate_service() -> EvaluateService:
    return EvaluateService(CoreJudge(build_llm()))


@lru_cache(maxsize=1)
def get_intro_service() -> IntroService:
    # 소개는 판정보다 길어서 시간과 출력 한도를 넉넉히 둔다
    return IntroService(CoreJudge(build_llm(), seconds=40.0, label="intro", max_tokens=8_000))
