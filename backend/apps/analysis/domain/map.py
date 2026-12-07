"""지도의 형식과 코드로 정하는 규칙. 기준은 docs/specs/api.md의 MapNode."""
import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

MAX_AREAS = 4
MAX_FEATURES = 4  # 영역 하나의 기능 수
MAX_LEAVES = 10
MAX_NODES = 15  # 모든 노드에 질문이 있고 질문은 15개
MAX_CODE_LINES = 80
MIN_NOTES = 3
MAX_NOTES = 5
# 코드로 알 수 없는 동기와 역할은 지어내지 않고 본인이 채우게 둔다
INTRO_BLANK = "만든 이유는 [직접 채우기]이고, 제가 맡은 역할은 [직접 채우기]입니다."


@dataclass(frozen=True)
class Position:
    x: float
    y: float


@dataclass(frozen=True)
class Why:
    choice: str
    alternative: str
    limit: str


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    label: str


@dataclass(frozen=True)
class Note:
    start: int
    end: int
    title: str
    body: str


@dataclass(frozen=True)
class CodeBlock:
    path: str
    start_line: int
    source: str
    notes: tuple[Note, ...]


@dataclass(frozen=True)
class MapNode:
    id: str
    name: str
    tech: str
    summary: str
    pitch: str
    pos: Position
    why: Why | None = None
    children: tuple["MapNode", ...] | None = None
    edges: tuple[Edge, ...] | None = None
    code: CodeBlock | None = None
    questions: tuple[()] = ()  # 질문은 A6에서 만든다
    inferred: bool = True  # 근거 검증(A5) 전의 설명은 모두 추정이다


def grid(count: int) -> list[Position]:
    """블록이 겹치지 않게 20~80 안에서 격자로 놓는다."""
    if count <= 0:
        return []
    columns = math.ceil(math.sqrt(count))
    rows = math.ceil(count / columns)

    def at(index: int, length: int) -> float:
        return 50 if length == 1 else round(20 + index * 60 / (length - 1), 1)

    return [Position(at(i % columns, columns), at(i // columns, rows)) for i in range(count)]


def node_id(wanted: str, fallback: str, used: set[str]) -> str:
    """영문 소문자, 숫자, -만 쓰고 형제끼리 겹치지 않게 한다."""
    base = re.sub(r"[^a-z0-9]+", "-", wanted.lower()).strip("-") or fallback
    result, number = base, 2
    while result in used:
        result, number = f"{base}-{number}", number + 1
    used.add(result)
    return result


def edges_between(raw: Iterable[tuple[str, str, str]], ids: dict[str, str]) -> tuple[Edge, ...]:
    """raw의 id를 실제 id로 바꾸고, 형제가 아닌 연결과 중복은 버린다."""
    found: dict[tuple[str, str], Edge] = {}
    for source, target, label in raw:
        a, b = ids.get(source), ids.get(target)
        if a and b and a != b and label.strip() and (a, b) not in found and (b, a) not in found:
            found[(a, b)] = Edge(a, b, label.strip())
    return tuple(found.values())


def window(start: int, end: int, show_from: int, show_to: int) -> tuple[int, int]:
    """후보 범위 안에서 보여 줄 줄. 80줄 이하면 전부, 넘으면 모델이 고른 구간(잘못됐으면 앞 80줄)."""
    if end - start + 1 <= MAX_CODE_LINES:
        return start, end
    if start <= show_from <= show_to <= end:
        return show_from, min(show_to, show_from + MAX_CODE_LINES - 1)
    return start, start + MAX_CODE_LINES - 1


def clean_notes(notes: Sequence[Note], first: int, last: int) -> tuple[Note, ...]:
    """범위를 벗어나거나 겹치는 해설을 버린다."""
    kept: list[Note] = []
    for note in sorted(notes, key=lambda n: (n.start, n.end)):
        inside = first <= note.start <= note.end <= last
        overlaps = bool(kept) and note.start <= kept[-1].end
        if inside and not overlaps and note.title.strip() and note.body.strip():
            kept.append(note)
    return tuple(kept[:MAX_NOTES])


def notes_needed(lines: int) -> int:
    return MIN_NOTES if lines >= 6 else 1
