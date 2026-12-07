"""지도의 형식과 코드로 정하는 규칙. 기준은 docs/specs/api.md의 MapNode."""
import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

MAX_FEATURES = 5  # 기능 수
MAX_STEPS = 10  # 지시문에 적는 성공 길의 단계 수
MAX_FAILURE_STEPS = 3  # 지시문에 적는 실패 길의 단계 수
HARD_STEPS = 14  # 성공 길에서 받아들이는 상한. 지시보다 길게 답해도 끝(화면 이동)이 잘리지 않게
HARD_FAILURE_STEPS = 4  # 실패 길은 따로 세어 성공 길이 길어도 잘리지 않게
MAX_PARTS = 6  # 전체 구조의 부품 수
MAX_CODE_LINES = 80
MAX_NOTES = 5
MAX_QUESTIONS = 15  # 지도 전체의 질문 수 (FR-10)
INTERVIEW_ITEMS = 6  # 면접관 모드에서 묻는 질문 수
MAX_KEYWORDS = 5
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
    guessed: bool = False  # 코드에서 직접 호출을 확인하지 못한 연결


@dataclass(frozen=True)
class Part:
    id: str
    layer: int  # 1 화면, 2 서버, 3 저장소와 외부 서비스
    name: str
    tech: str
    summary: str


@dataclass(frozen=True)
class Link:
    source: str
    target: str
    label: str


@dataclass(frozen=True)
class Architecture:
    parts: tuple[Part, ...]
    links: tuple[Link, ...]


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
class Segment:
    """데이터가 한 번 출발해 도착할 때까지."""

    source: str
    target: str
    steps: tuple[str, ...]  # 하위 노드 id
    failure: bool = False  # 실패했을 때만 지나는 길


@dataclass(frozen=True)
class Io:
    receives: str
    passes: str
    branches: tuple[str, ...] = ()


@dataclass(frozen=True)
class Question:
    id: str
    q: str
    weak: str  # 흔히 나오는 얕은 답변
    strong: str  # 현업자가 납득하는 답변
    follow_up: str | None = None
    inferred: bool = True  # 근거 검증(A5) 전의 답변은 추정이다


@dataclass(frozen=True)
class Point:
    """면접 답변에서 짚어야 하는 핵심."""

    label: str
    why: str
    follow: str  # 빠졌을 때의 꼬리 질문
    keywords: tuple[str, ...]  # 판정 요청이 실패했을 때 화면이 쓰는 낱말


@dataclass(frozen=True)
class InterviewItem:
    question_id: str
    path: tuple[str, ...]  # 질문이 있는 노드까지의 id (root 제외)
    points: tuple[Point, ...]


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
    flow: bool | None = None  # 하위 노드가 실행 순서인 기능
    architecture: Architecture | None = None  # 최상위 노드에만
    segments: tuple[Segment, ...] | None = None  # 기능에만
    io: Io | None = None  # 단계에만
    questions: tuple[Question, ...] = ()  # root와 기능에만
    inferred: bool = True  # 근거 검증(A5) 전의 설명은 모두 추정이다


def question_share(features: int) -> int:
    """기능 하나에 두는 질문 수. 남는 질문은 전체(root)에 둔다."""
    return {1: 6, 2: 5, 3: 4, 4: 3}.get(features, 2)


def keywords(words: Iterable[str]) -> tuple[str, ...]:
    """소문자, 공백 없음, 겹치지 않게."""
    cleaned = (re.sub(r"\s+", "", word).lower() for word in words)
    return tuple(dict.fromkeys(word for word in cleaned if len(word) >= 2))[:MAX_KEYWORDS]


def same_question(text: str) -> str:
    """겹치는 질문을 찾을 때 견주는 모양."""
    return re.sub(r"[\W_]+", "", text).lower()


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


def architecture(parts: Sequence[Part], links: Sequence[Link]) -> Architecture:
    """층은 1~3으로 맞추고, 없는 부품을 가리키는 연결은 버린다."""
    kept = [Part(p.id, min(max(p.layer, 1), 3), p.name, p.tech, p.summary) for p in parts[:MAX_PARTS]]
    ids = {p.id for p in kept}
    if len(kept) < 2 or len(ids) != len(kept):
        raise ValueError("부품이 둘 미만이거나 id가 겹침")
    joined = tuple(l for l in links if l.source in ids and l.target in ids and l.source != l.target)
    return Architecture(tuple(sorted(kept, key=lambda p: p.layer)), joined)


def shown_range(start: int, end: int, notes: Sequence[Note]) -> tuple[int, int]:
    """보여 줄 줄. 80줄 이하면 전부, 넘으면 해설이 시작되는 곳 근처의 80줄."""
    if end - start + 1 <= MAX_CODE_LINES:
        return start, end
    inside = [n.start for n in notes if start <= n.start <= end]
    first = max(start, min(inside) - 3) if inside else start
    return first, min(end, first + MAX_CODE_LINES - 1)


_CODE_NAME = re.compile(
    r"\b[\w-]+\.(?:py|tsx?|jsx?|java|kt|go|rb|php|rs|cs|vue|svelte)\b"  # 파일명
    r"|\b[a-z]+(?:_[a-z0-9]+)+\b|\b[a-z]{2,}[A-Z]\w*\b|\b\w+\(\)"  # snake_case, camelCase, 호출
)


def code_names(text: str) -> tuple[str, ...]:
    """말로 하는 설명에 섞인 파일명, 함수명, 변수명."""
    return tuple(dict.fromkeys(_CODE_NAME.findall(text)))


def spoken(definition: str, flow: Sequence[str], caution: str = "") -> str:
    """면접에서 말하는 설명: 한 줄 정의, 흐름, 헷갈리기 쉬운 점."""
    text = definition.strip() + "\n\n" + "\n".join(f"{i}. {line.strip()}" for i, line in enumerate(flow, 1))
    return f"{text}\n\n헷갈리기 쉬운 점: {caution.strip()}" if caution.strip() else text


def clean_notes(notes: Sequence[Note], first: int, last: int) -> tuple[Note, ...]:
    """범위를 벗어나거나 겹치는 해설을 버린다."""
    kept: list[Note] = []
    for note in sorted(notes, key=lambda n: (n.start, n.end)):
        inside = first <= note.start <= note.end <= last
        overlaps = bool(kept) and note.start <= kept[-1].end
        if inside and not overlaps and note.title.strip() and note.body.strip():
            kept.append(note)
    return tuple(kept[:MAX_NOTES])
