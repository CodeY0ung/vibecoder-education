from abc import ABC, abstractmethod
from pathlib import Path
from threading import Event

from apps.analysis.domain.job import Collection, Repository
from apps.analysis.domain.outline import ParsedFile


class RepositorySource(ABC):
    @abstractmethod
    async def check(self, repository: Repository, logged_in: bool) -> None:
        """공개 저장소이고 크기 한도 안인지 확인한다."""

    @abstractmethod
    async def download(self, repository: Repository, destination: Path) -> None:
        """저장소를 zip 파일로 내려받는다."""


class ArchiveExtractor(ABC):
    @abstractmethod
    def extract(self, archive: Path, destination: Path, stop: Event, strip_root: bool) -> Collection:
        """분석에 쓸 파일만 푼다. stop이 켜지면 중단한다."""


class CodeParser(ABC):
    @abstractmethod
    def parse(self, language: str, text: str) -> ParsedFile | None:
        """파서가 없는 언어는 None."""


class Workspace(ABC):
    @abstractmethod
    def create(self, job_id: str) -> Path: ...

    @abstractmethod
    def remove(self, job_id: str) -> None: ...

    @abstractmethod
    def job_ids(self) -> list[str]: ...
