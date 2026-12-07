import tempfile
from functools import lru_cache
from pathlib import Path

from apps.analysis.adapter.outbound.anthropic_llm import AnthropicLlm
from apps.analysis.adapter.outbound.claude_cli_llm import ClaudeCliLlm
from apps.analysis.adapter.outbound.github_source import GitHubSource
from apps.analysis.adapter.outbound.language_pack_parser import LanguagePackParser
from apps.analysis.adapter.outbound.temp_workspace import TempWorkspace
from apps.analysis.adapter.outbound.tree_sitter_parser import TreeSitterParser
from apps.analysis.adapter.outbound.zip_extractor import ZipExtractor
from apps.analysis.app.job_service import JobService
from apps.analysis.app.llm_gateway import LlmGateway
from apps.analysis.app.map_builder import MapBuilder
from apps.analysis.app.outline_builder import OutlineBuilder
from apps.analysis.app.ports.output import LlmClient
from apps.analysis.domain.limits import Limits
from core.config import get_settings

DEFAULT_MODEL = "claude-haiku-5-5"
# 헤드리스는 호출마다 claude 프로세스가 떠서 동시 호출을 줄인다
CLI_PARALLEL = 6


def build_llm_client() -> LlmClient:
    settings = get_settings()
    model = settings.llm_model or DEFAULT_MODEL
    if settings.llm_provider == "claude-cli":  # 개발용 헤드리스 모드
        return ClaudeCliLlm(model)
    if settings.llm_provider == "anthropic":
        return AnthropicLlm(settings.llm_api_key, model)
    raise ValueError("LLM_PROVIDER는 anthropic 또는 claude-cli여야 합니다.")


@lru_cache(maxsize=1)
def get_llm_gateway() -> LlmGateway:
    limits = Limits()
    parallel = CLI_PARALLEL if get_settings().llm_provider == "claude-cli" else limits.llm_parallel
    return LlmGateway(build_llm_client(), limits.llm_input_chars, parallel, limits.llm_seconds)


def get_map_builder() -> MapBuilder:
    return MapBuilder(get_llm_gateway())


@lru_cache(maxsize=1)
def get_job_service() -> JobService:
    limits = Limits()
    # 질문(A6) 전의 결과는 api.md의 조건을 채우지 못하므로 개발 설정에서만 돌려준다
    mapper = get_map_builder() if get_settings().llm_provider == "claude-cli" else None
    return JobService(
        mapper=mapper,
        source=GitHubSource(limits, token=get_settings().github_token),
        extractor=ZipExtractor(limits),
        outliner=OutlineBuilder(TreeSitterParser(fallback=LanguagePackParser())),
        workspace=TempWorkspace(Path(tempfile.gettempdir()) / "vibeon-jobs"),
        limits=limits,
    )
