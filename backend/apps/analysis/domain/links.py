"""코드 조각 사이의 연결을 모델 없이 찾는다: 화면 코드의 HTTP 호출 → 서버의 라우트, 그리고 함수 호출."""
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

from apps.analysis.domain.candidates import Candidate
from apps.analysis.domain.outline import Outline

HTTP, CALL = "http", "call"

_URL = re.compile(r"""["'`]((?:https?://[^/"'`]+)?/[A-Za-z0-9_\-./{}$:]*[A-Za-z0-9_}/])["'`]""")
_CALLS_HTTP = re.compile(r"\bfetch\(|\baxios\b|\burl\s*:|\.(get|post|put|patch|delete)\s*(<[^()]*>)?\(")
_METHOD = re.compile(r"""\.(get|post|put|patch|delete)\s*(?:<[^()]*>)?\(|method\s*:\s*["'](\w+)["']""", re.I)
# 같은 파일에 선언한 라우터 접두사 (FastAPI, Flask, Spring)
_PREFIX = re.compile(
    r"""(?:APIRouter|Blueprint)\([^)]*?(?:prefix|url_prefix)\s*=\s*["']([^"']*)["']"""
    r"""|@RequestMapping\(\s*(?:value\s*=\s*)?["']([^"']*)["']\s*\)\s*(?:public\s+)?class"""
)
_CLIENT_FILES = (".ts", ".tsx", ".js", ".jsx", ".vue", ".svelte", ".dart", ".swift", ".kt")


@dataclass(frozen=True)
class Link:
    source: str  # 후보 번호
    target: str
    kind: str


def _segments(url: str) -> list[str]:
    url = re.sub(r"^https?://[^/]+", "", url).split("?")[0]
    return ["*" if re.search(r"^[:{$]", part) else part for part in url.split("/") if part]


def _body(text: str, start: int, end: int) -> str:
    return "\n".join(text.split("\n")[start - 1 : end])


def _method(code: str) -> str:
    return next((m.group(1) or m.group(2) for m in _METHOD.finditer(code)), "").upper()


def _full_path(text: str, route: str) -> str:
    match = _PREFIX.search(text)
    prefix = (match.group(1) or match.group(2) or "") if match else ""
    return f"{prefix}/{route}"


def _client_functions(outline: Outline, texts: Mapping[str, str]) -> dict[str, dict[str, set[tuple[str, str]]]]:
    """주소를 직접 적은 함수: 이름 -> 속한 클래스 -> {(메서드, 주소)}. 자동 생성 클라이언트와 직접 만든 api 함수."""
    found: dict[str, dict[str, set[tuple[str, str]]]] = {}
    for item in outline.files:
        if not item.path.endswith(_CLIENT_FILES) or item.routes:
            continue
        for symbol in item.symbols:
            code = _body(texts[item.path], symbol.start_line, symbol.end_line)
            if symbol.kind == "class" or not _CALLS_HTTP.search(code):
                continue
            owner = next((c.name for c in item.symbols if c.kind == "class"
                          and c.start_line < symbol.start_line and symbol.end_line <= c.end_line), "")
            for url in _URL.findall(code):
                if _segments(url):
                    found.setdefault(symbol.name, {}).setdefault(owner, set()).add((_method(code), url))
    return found


def find_links(outline: Outline, texts: Mapping[str, str], found: tuple[Candidate, ...]) -> tuple[Link, ...]:
    by_path = {item.path: item for item in outline.files}
    functions = _client_functions(outline, texts)
    handlers = [
        (route, candidate) for candidate in found for route in by_path[candidate.path].routes
        if candidate.start_line - 4 <= route.line <= candidate.end_line
    ]

    def serving(method: str, url: str) -> Candidate | None:
        wanted = _segments(url)
        scored = []
        for route, candidate in handlers:
            have = _segments(_full_path(texts[candidate.path], route.path))
            if (method and route.method not in (method, "ANY")) or not have or len(have) > len(wanted):
                continue
            head, tail = wanted[: -len(have)], wanted[-len(have) :]
            if all(a == b or "*" in (a, b) for a, b in zip(have, tail)):
                same = sum(a == b for a, b in zip(have, tail))
                scored.append(((len(have), same, PurePosixPath(candidate.path).stem in head), candidate))
        if not scored:
            return None
        best = max(score for score, _ in scored)
        winners = [c for score, c in scored if score == best]
        return winners[0] if len(winners) == 1 else None  # 둘 이상이면 모르는 것으로 둔다

    links: dict[tuple[str, str], Link] = {}
    for a in found:
        code = _body(texts[a.path], a.start_line, a.end_line)
        if a.path.endswith(_CLIENT_FILES):
            calls = {(_method(code), url) for url in _URL.findall(code)} if _CALLS_HTTP.search(code) else set()
            for name, owners in functions.items():
                if name == a.name or not re.search(rf"\b{re.escape(name)}\s*[(<]", code):
                    continue
                for owner, urls in owners.items():
                    # 같은 이름이 여러 클래스에 있으면 '클래스.이름'으로 부른 것만 잇는다
                    if len(owners) == 1 or (owner and re.search(rf"\b{re.escape(owner)}\s*\.\s*{re.escape(name)}\b", code)):
                        calls |= urls
            for method, url in calls:
                target = serving(method, url)
                if target and target != a:
                    links[(a.id, target.id)] = Link(a.id, target.id, HTTP)
        reachable = {a.path, *by_path[a.path].references}
        for b in found:
            if b == a or b.path not in reachable or len(b.name) <= 2 or (a.id, b.id) in links:
                continue
            # 나를 감싸는 정의의 이름이 내 안에 나오는 것은 호출로 보지 않는다
            outer = a.path == b.path and b.start_line <= a.start_line and a.end_line <= b.end_line
            if not outer and re.search(rf"\b{re.escape(b.name)}\b", code):
                links[(a.id, b.id)] = Link(a.id, b.id, CALL)
    return tuple(links.values())
