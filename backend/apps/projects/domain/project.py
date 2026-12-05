import re
from dataclasses import dataclass

from apps.projects.domain.errors import InvalidSourceUrl

_GITHUB_URL = re.compile(r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9._-]+?(\.git)?/?")


@dataclass(frozen=True)
class Project:
    id: str
    source_url: str

    def __post_init__(self) -> None:
        if not _GITHUB_URL.fullmatch(self.source_url):
            raise InvalidSourceUrl(self.source_url)
