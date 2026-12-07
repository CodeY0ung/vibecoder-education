"""보여 줄 코드 조각의 후보. 줄 번호는 파서가 정하고, LLM은 후보의 번호만 고른다."""
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

from apps.analysis.domain import files, languages
from apps.analysis.domain.map import MAX_CODE_LINES
from apps.analysis.domain.outline import FileOutline, Outline, Symbol

MAX_CANDIDATES = 150
PER_FILE = 8
MIN_LINES = 4
LONGEST = 250  # 이보다 긴 정의는 안쪽의 함수를 후보로 쓴다


@dataclass(frozen=True)
class Candidate:
    id: str
    path: str
    name: str
    start_line: int
    end_line: int


def showable(item: FileOutline) -> bool:
    """테스트, 생성 코드, 설정 값, 문서는 보여 주지 않는다."""
    path = PurePosixPath(item.path)
    if item.is_test or item.is_config or languages.is_generated(path):
        return False
    return bool(item.tables) or files.is_source(path)


def _fits(symbol: Symbol, symbols: tuple[Symbol, ...]) -> bool:
    length = symbol.end_line - symbol.start_line + 1
    if length < MIN_LINES:
        return False
    if length <= MAX_CODE_LINES:
        return True
    inner = any(
        s != symbol and symbol.start_line <= s.start_line and s.end_line <= symbol.end_line
        and MIN_LINES <= s.end_line - s.start_line + 1 <= MAX_CODE_LINES
        for s in symbols
    )
    return length <= LONGEST and not inner


def build_candidates(outline: Outline, texts: Mapping[str, str]) -> tuple[Candidate, ...]:
    found: list[Candidate] = []
    for item in outline.files:  # 점수순
        if not showable(item) or item.path not in texts:
            continue
        spans = [(s.name, s.start_line, s.end_line) for s in item.symbols if _fits(s, item.symbols)]
        # 심볼이 없는 짧은 파일(화면 템플릿, 스키마 등)은 파일 전체가 후보다
        if not spans and MIN_LINES <= item.lines <= MAX_CODE_LINES and item.language not in ("css", "html", "other"):
            spans = [(PurePosixPath(item.path).name, 1, item.lines)]
        for name, start, end in spans[:PER_FILE]:
            if len(found) == MAX_CANDIDATES:
                return tuple(found)
            found.append(Candidate(f"c{len(found) + 1}", item.path, name, start, end))
    return tuple(found)


def with_handlers(outline: Outline, found: tuple[Candidate, ...]) -> tuple[Candidate, ...]:
    """파일당 후보 수에 밀려난 라우트 처리 함수를 더한다. 흐름을 이으려면 빠지면 안 된다."""
    result = list(found)
    taken = {(c.path, c.start_line) for c in result}
    for item in outline.files:
        if not showable(item):
            continue
        for route in item.routes:
            near = [s for s in item.symbols if s.start_line - 4 <= route.line <= s.end_line and s.kind != "class"]
            if not near:
                continue
            symbol = min(near, key=lambda s: s.end_line - s.start_line)
            if (item.path, symbol.start_line) not in taken:
                taken.add((item.path, symbol.start_line))
                result.append(Candidate(f"c{len(result) + 1}", item.path, symbol.name, symbol.start_line, symbol.end_line))
    return tuple(result)


def numbered(text: str, start: int, end: int) -> str:
    lines = text.split("\n")
    return "\n".join(f"{n}| {lines[n - 1].rstrip(chr(13))}" for n in range(start, min(end, len(lines)) + 1))


def excerpt(text: str, start: int, end: int) -> str:
    """화면에 보여 줄 원문 그대로의 줄."""
    return "\n".join(line.rstrip("\r") for line in text.split("\n")[start - 1 : end])
