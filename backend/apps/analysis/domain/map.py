"""지도의 형식과 코드로 정하는 규칙. 기준은 docs/specs/api.md의 MapNode."""
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass

# 근거는 evidence.py, 질문과 면접 항목은 questions.py(4번 면접 담당)에 있다. 다른 파일이 rules.Question처럼 쓰던 이름도 그대로 쓸 수 있게 가져 둔다.
from apps.analysis.domain.evidence import Evidence
from apps.analysis.domain.questions import (  # noqa: F401
    INTERVIEW_ITEMS,
    MAX_QUESTIONS,
    InterviewItem,
    Point,
    Question,
    interview_violations,
    keywords,
    question_share,
    same_question,
)

MAX_FEATURES = 5  # 기능 수
MAX_STEPS = 10  # 지시문에 적는 성공 길의 단계 수
MAX_FAILURE_STEPS = 3  # 지시문에 적는 실패 길의 단계 수
HARD_STEPS = 14  # 성공 길에서 받아들이는 상한. 지시보다 길게 답해도 끝(화면 이동)이 잘리지 않게
HARD_FAILURE_STEPS = 4  # 실패 길은 따로 세어 성공 길이 길어도 잘리지 않게
MAX_PARTS = 6  # 전체 구조의 부품 수
MAX_CODE_LINES = 80
MAX_NOTES = 5
PROVEN_SHARE = 0.8  # 아래 설명 중 이만큼이 확인되면 그것으로 만든 위의 설명도 확인된 것으로 본다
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
    name: str = ""  # 고른 방법의 짧은 이름. 이 칸이 생기기 전 결과에는 없다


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
    source_side: str | None = None  # 출발한 곳이 있는 칸: SIDES 중 하나
    target_side: str | None = None  # 도착한 곳이 있는 칸


@dataclass(frozen=True)
class Io:
    receives: str
    passes: str
    branches: tuple[str, ...] = ()
    side: str | None = None  # 이 단계의 코드가 있는 칸: CLIENT 또는 SERVER (코드로 정한다)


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
    evidence: tuple[Evidence, ...] | None = None  # 확인된 근거. 없으면 inferred는 True다
    inferred: bool = True


# 기능 화면을 나누는 칸: 화면, 서버, 저장소와 외부 서비스
CLIENT, SERVER, STORE = "client", "server", "store"
SIDES = (CLIENT, SERVER, STORE)
_CLIENT_DIRS = {
    "frontend", "client", "web", "webapp", "components", "screens", "views", "hooks", "store", "stores",
    "reducers", "actions", "ui", "styles", "public",
}
_SERVER_DIRS = {
    "backend", "server", "api", "routes", "controllers", "middleware", "middlewares", "services",
    "repositories", "migrations", "prisma", "db", "models", "handlers",
}
_CLIENT_FILES = (".tsx", ".jsx", ".vue", ".svelte", ".html", ".css", ".scss", ".dart", ".swift")
_JS_FILES = (".ts", ".js", ".mjs", ".cjs")
_USES_REACT = re.compile(r"""from\s+["'](react|react-dom|next/navigation|next/router)["']|\buse(State|Effect)\(|</\w""")


def side(path: str, text: str) -> str:
    """코드 파일이 화면 쪽인지 서버 쪽인지. 지시문, 폴더 이름, 확장자 순서로 본다."""
    head = text[:400]
    if re.search(r"""^\s*["']use server["']""", head, re.M):
        return SERVER
    if re.search(r"""^\s*["']use client["']""", head, re.M):
        return CLIENT
    for folder in path.lower().split("/")[:-1]:  # 위의 폴더가 먼저다: frontend/src/api는 화면 쪽
        if folder in _CLIENT_DIRS:
            return CLIENT
        if folder in _SERVER_DIRS:
            return SERVER
    if path.endswith(_CLIENT_FILES):
        return CLIENT
    if path.endswith(_JS_FILES):
        stem = path.rsplit("/", 1)[-1].split(".")[0].lower()
        return CLIENT if stem in ("client", "browser") or _USES_REACT.search(text) else SERVER
    return SERVER  # 그 밖의 언어(Python, Go, Java 등)는 서버 코드다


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
    r"|\b[a-z]+(?:_[a-z0-9]+)+\b|\b[a-z]{2,}[A-Z]\w*\b|\b\w+\(\)",  # snake_case, camelCase, 호출
    re.ASCII,  # 한글 조사는 이름이 아니다. 'onSubmit으로'에서 onSubmit만 읽는다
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


_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def violations(root: MapNode, interview: Sequence[InterviewItem], with_questions: bool = True) -> list[str]:
    """with_questions가 False면 면접 질문을 만들지 않은 지도라 질문 수와 면접 항목은 보지 않는다."""
    """docs/specs/api.md의 지도 조건 9가지와 면접 항목 조건 중 어긴 것. 비어 있으면 화면에 그대로 쓸 수 있다."""
    found: list[str] = []
    features = root.children or ()
    if root.id != "root":
        found.append("1 맨 위 노드의 id가 root가 아님")
    if not 1 <= len(features) <= MAX_FEATURES:
        found.append("4 기능 수가 1~5개가 아님")
    questions: dict[str, tuple[str, ...]] = {q.id: () for q in root.questions}
    asked = len(root.questions)
    if with_questions and not root.questions:
        found.append("6 root에 질문이 없음")
    nodes = [root]
    for feature in features:
        nodes.append(feature)
        steps = feature.children or ()
        nodes.extend(steps)
        ids = [step.id for step in steps]
        if not feature.flow or not 1 <= len(steps) <= 18:
            found.append(f"4 {feature.id}: 단계가 1~18개인 기능이 아님")
        order = [step for segment in feature.segments or () for step in segment.steps]
        failures = [segment.failure for segment in feature.segments or ()]
        if order != ids or failures != sorted(failures):
            found.append(f"2 {feature.id}: segments가 단계 순서와 다르거나 실패 길이 앞에 있음")
        if any(edge.source not in ids or edge.target not in ids for edge in feature.edges or ()):
            found.append(f"7 {feature.id}: 없는 단계를 잇는 연결")
        if with_questions and not feature.questions:
            found.append(f"6 {feature.id}: 질문이 없음")
        asked += len(feature.questions)
        for question in feature.questions:
            if question.id in questions:
                found.append(f"3 질문 id가 겹침: {question.id}")
            questions[question.id] = (feature.id,)
        for step in steps:
            if step.children:
                found.append(f"2 {step.id}: 단계 아래에 노드가 있음")
            if step.questions:
                found.append(f"6 {step.id}: 단계에 질문이 있음")
            code = step.code
            if code is None or step.io is None:
                found.append(f"4 {step.id}: 단계에 code나 io가 없음")
                continue
            last = code.start_line + code.source.count("\n")
            spans = [(note.start, note.end) for note in code.notes]
            inside = all(code.start_line <= a <= b <= last for a, b in spans)
            apart = all(first[1] < second[0] for first, second in zip(spans, spans[1:]))
            if not spans or not inside or not apart or last - code.start_line + 1 > MAX_CODE_LINES:
                found.append(f"5 {step.id}: 줄 해설이 없거나 범위를 벗어나거나 겹침")
    if (asked != MAX_QUESTIONS) if with_questions else asked:  # 질문을 끄면 하나도 없어야 한다
        found.append(f"6 질문이 {MAX_QUESTIONS}개가 아님")
    for siblings in (features, *(feature.children or () for feature in features)):
        names = [node.id for node in siblings]
        if len(set(names)) != len(names) or not all(_ID.fullmatch(name) for name in names):
            found.append("3 노드 id의 모양이 다르거나 형제끼리 겹침")
    for node in nodes:
        if not 15 <= node.pos.x <= 85 or not 15 <= node.pos.y <= 85:
            found.append(f"8 {node.id}: pos가 15~85 밖")
        for item in (node, *node.questions):
            if not item.evidence and not item.inferred:
                found.append(f"9 {item.id}: 근거 없는 설명에 추정 표시가 없음")
    if with_questions:
        found.extend(interview_violations(questions, interview))
    elif interview:
        found.append("면접 질문을 만들지 않는데 면접 항목이 있음")
    return found
