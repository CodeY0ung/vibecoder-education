import tempfile
from functools import lru_cache
from pathlib import Path

from apps.analysis.adapter.outbound.github_source import GitHubSource
from apps.analysis.adapter.outbound.temp_workspace import TempWorkspace
from apps.analysis.adapter.outbound.tree_sitter_parser import TreeSitterParser
from apps.analysis.adapter.outbound.zip_extractor import ZipExtractor
from apps.analysis.app.job_service import JobService
from apps.analysis.app.outline_builder import OutlineBuilder
from apps.analysis.domain.limits import Limits
from core.config import get_settings


@lru_cache(maxsize=1)
def get_job_service() -> JobService:
    limits = Limits()
    return JobService(
        source=GitHubSource(limits, token=get_settings().github_token),
        extractor=ZipExtractor(limits),
        outliner=OutlineBuilder(TreeSitterParser()),
        workspace=TempWorkspace(Path(tempfile.gettempdir()) / "vibeon-jobs"),
        limits=limits,
    )
