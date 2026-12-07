"""지도 만들기: 계획 1회(기능과 실행 순서) → 단계 설명(병렬) → 기능 설명(병렬) → 전체 구조와 소개.

LLM은 후보 번호를 고르고 글을 쓴다. 코드 원문, 줄 범위, 위치, id, 연결의 확인 여부는 코드가 정한다.
"""
import asyncio
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Any, TypeVar

from apps.analysis.app import map_prompts as prompts
from apps.analysis.app.llm_gateway import LlmGateway
from apps.analysis.domain import candidates as snippets
from apps.analysis.domain import languages
from apps.analysis.domain import map as rules
from apps.analysis.domain.candidates import Candidate
from apps.analysis.domain.errors import LlmFailed
from apps.analysis.domain.links import HTTP, Link, find_links
from apps.analysis.domain.llm import Effort, LlmRequest
from apps.analysis.domain.outline import Outline, Symbol

logger = logging.getLogger(__name__)

TREE_CHARS = 30_000
CODE_CHARS = 100_000
README_CHARS = 4_000
LINKS_SHOWN = 200
SUPPLEMENT_FILES = 5  # 파서가 없는 언어에서 심볼을 보완할 파일 수
SUPPLEMENT_BELOW = 8  # 후보가 이보다 적을 때만 보완한다
_UNUSABLE = "AI가 지도를 만들지 못했습니다. 잠시 후 다시 시도해 주세요."

Parsed = TypeVar("Parsed")


@dataclass(frozen=True)
class _Step:
    id: str
    name: str
    candidate: Candidate
    passes: str


@dataclass(frozen=True)
class _Feature:
    id: str
    name: str
    steps: tuple[_Step, ...]


class MapBuilder:
    def __init__(self, gateway: LlmGateway) -> None:
        self._gateway = gateway

    async def build(
        self, folder: Path, outline: Outline, name: str, on_step: Callable[[int], None] = lambda _: None
    ) -> rules.MapNode:
        texts = {item.path: (folder / item.path).read_text(encoding="utf-8") for item in outline.files}
        outline = await self._supplement(outline, texts)
        found = snippets.with_handlers(outline, snippets.build_candidates(outline, texts))
        if not found:
            raise LlmFailed("설명할 코드를 찾지 못했습니다. 소스 코드가 있는 저장소인지 확인해 주세요.")

        links = find_links(outline, texts, found)
        context = self._context(name, outline, texts, found, links)
        features = await self._plan(context, found)
        on_step(2)

        # 여러 기능이 같이 쓰는 코드는 한 번만 설명한다
        unique: dict[str, _Step] = {}
        for feature in features:
            for step in feature.steps:
                unique.setdefault(step.candidate.id, step)  # 설명은 먼저 나온 단계 이름으로 요청한다
        leaves = await asyncio.gather(*(self._leaf(step, texts) for step in unique.values()))
        explained = {cid: leaf for cid, leaf in zip(unique, leaves) if leaf is not None}
        kept = [
            (feature, [s for s in feature.steps if s.candidate.id in explained]) for feature in features
        ]
        built = await asyncio.gather(
            *(self._feature(feature, steps, explained, links) for feature, steps in kept if steps)
        )
        if not built:
            raise LlmFailed(_UNUSABLE)

        root, blueprint = await asyncio.gather(
            self._root(name, texts, built), self._architecture(context)
        )
        return replace(root, architecture=blueprint)

    # 호출과 재시도

    async def _ask(
        self, feature: str, system: str, prompt: str, schema: dict[str, Any], effort: Effort,
        parse: Callable[[dict[str, Any]], Parsed],
    ) -> Parsed:
        """실패하면 이유를 붙여 high로 한 번 더 부른다."""
        try:
            reply = await self._gateway.generate(LlmRequest(feature, system, prompt, schema, effort))
            return parse(reply.data)
        except (LlmFailed, ValueError, KeyError, TypeError) as error:
            reason = str(error) if isinstance(error, ValueError) else "결과 형식이 맞지 않음"
            retry = f"{prompt}\n\n이전 결과는 쓸 수 없었다: {reason}. 규칙을 지켜 다시 만들어라."
            reply = await self._gateway.generate(LlmRequest(feature, system, retry, schema, "high"))
            try:
                return parse(reply.data)
            except (ValueError, KeyError, TypeError) as second:
                raise LlmFailed(_UNUSABLE) from second

    # 파서가 없는 언어 보완

    async def _supplement(self, outline: Outline, texts: Mapping[str, str]) -> Outline:
        if len(snippets.build_candidates(outline, texts)) >= SUPPLEMENT_BELOW:
            return outline
        targets = [
            item for item in outline.files
            if snippets.showable(item) and not item.symbols and item.language not in ("css", "html")
            and rules.MAX_CODE_LINES < item.lines and item.chars <= CODE_CHARS // 4
        ][:SUPPLEMENT_FILES]

        async def symbols(path: str, count: int) -> tuple[str, tuple[Symbol, ...]]:
            lines = texts[path].split("\n")
            try:
                reply = await self._gateway.generate(LlmRequest(
                    "symbols", prompts.SYMBOL_SYSTEM, snippets.numbered(texts[path], 1, count),
                    prompts.SYMBOL_SCHEMA, "low",
                ))
                return path, tuple(
                    Symbol(s["name"], "function", s["start_line"], s["end_line"]) for s in reply.data["symbols"]
                    # 이름이 그 줄에 실제로 있는 것만 믿는다
                    if 1 <= s["start_line"] <= s["end_line"] <= len(lines)
                    and s["name"].split(".")[-1] in " ".join(lines[s["start_line"] - 1 : s["start_line"] + 1])
                )
            except (LlmFailed, KeyError, TypeError):  # 보완은 실패하면 건너뛴다
                return path, ()

        found = dict(await asyncio.gather(*(symbols(item.path, item.lines) for item in targets)))
        files = tuple(replace(item, symbols=found[item.path]) if found.get(item.path) else item for item in outline.files)
        return replace(outline, files=files)

    # 계획

    async def _plan(self, context: str, found: tuple[Candidate, ...]) -> tuple[_Feature, ...]:
        by_id = {c.id: c for c in found}

        def parse(data: dict[str, Any]) -> tuple[_Feature, ...]:
            features, feature_ids = [], set()
            for number, raw in enumerate(data["features"][: rules.MAX_FEATURES], 1):
                steps, step_ids, seen = [], set(), set()
                for index, item in enumerate(raw["steps"][: rules.MAX_STEPS], 1):
                    candidate = by_id.get(item["candidate"])
                    if candidate is None or candidate.id in seen:
                        continue
                    seen.add(candidate.id)
                    steps.append(_Step(
                        rules.node_id(item["id"], f"step-{index}", step_ids),
                        item["name"].strip() or candidate.name, candidate, item["passes"].strip(),
                    ))
                if steps:
                    feature_id = rules.node_id(raw["id"], f"feature-{number}", feature_ids)
                    features.append(_Feature(feature_id, raw["name"].strip() or feature_id, tuple(steps)))
            if not features:
                raise ValueError("candidates에 있는 번호를 고른 기능이 하나도 없음")
            return tuple(features)

        return await self._ask("map-plan", prompts.PLAN_SYSTEM, context, prompts.PLAN_SCHEMA, "high", parse)

    def _context(
        self, name: str, outline: Outline, texts: Mapping[str, str], found: tuple[Candidate, ...],
        links: tuple[Link, ...],
    ) -> str:
        """계획과 전체 구조를 만들 때 보내는 저장소 요약."""
        tree, size = [], 0
        for item in outline.files:
            routes = " ".join(f"{r.method} {r.path}" for r in item.routes[:8])
            tables = " ".join(t.name for t in item.tables[:8])
            uses = " ".join(item.references[:6])
            line = f"{item.path} ({item.language}, {item.lines}줄)"
            line += f" 라우트: {routes}" if routes else ""
            line += f" 테이블: {tables}" if tables else ""
            line += f" 사용: {uses}" if uses else ""
            if size + len(line) > TREE_CHARS:
                tree.append("… (이하 생략)")
                break
            tree.append(line)
            size += len(line) + 1

        bodies, size = [], 0
        for path in outline.selected:
            body = f"<file path=\"{path}\">\n{texts[path]}\n</file>"
            if size + len(body) > CODE_CHARS:
                continue
            bodies.append(body)
            size += len(body)

        listing = "\n".join(f"{c.id} {c.path}:{c.start_line}-{c.end_line} {c.name}" for c in found)
        # 화면에서 서버로 가는 연결을 먼저 담는다
        wiring = "\n".join(
            f"{l.source} → {l.target} ({l.kind})"
            for l in sorted(links, key=lambda l: l.kind != HTTP)[:LINKS_SHOWN]
        )
        return (
            f"저장소 이름: {name}\n\n## 파일 목록 (중요한 순서)\n" + "\n".join(tree)
            + f"\n\n## candidates\n{listing}\n\n## 연결\n{wiring}\n\n## 주요 파일 내용\n" + "\n".join(bodies)
        )

    # 설명

    async def _leaf(self, step: _Step, texts: Mapping[str, str]) -> rules.MapNode | None:
        candidate = step.candidate
        text = texts[candidate.path]
        start, end = candidate.start_line, candidate.end_line

        def parse(data: dict[str, Any]) -> rules.MapNode:
            first, last = rules.window(start, end, data["show_from"], data["show_to"])
            notes = rules.clean_notes(
                [rules.Note(n["from"], n["to"], n["title"], n["body"]) for n in data["notes"]], first, last
            )
            needed = rules.notes_needed(last - first + 1)
            if len(notes) < needed:
                raise ValueError(f"{first}~{last}줄 안에서 겹치지 않는 notes가 {needed}개 이상이어야 함")
            code = rules.CodeBlock(candidate.path, first, snippets.excerpt(text, first, last), notes)
            return rules.MapNode(
                id=step.id, name=step.name, tech=data["tech"], summary=data["summary"], pitch=data["pitch"],
                pos=rules.Position(50, 50), why=rules.Why(**data["why"]), code=code,
            )

        header = snippets.numbered(text, 1, min(20, start - 1)) if start > 1 else ""
        prompt = (
            f"파일: {candidate.path}\n단계 이름: {step.name}\n"
            + (f"\n## 파일 앞부분 (참고용)\n{header}\n" if header else "")
            + f"\n## 설명할 코드 ({start}~{end}줄)\n{snippets.numbered(text, start, end)}"
        )
        try:
            return await self._ask("explain", prompts.LEAF_SYSTEM, prompt, prompts.LEAF_SCHEMA, "medium", parse)
        except LlmFailed:  # 한 단계가 실패해도 나머지 지도는 만든다
            logger.warning("explain failed")
            return None

    async def _feature(
        self, feature: _Feature, steps: list[_Step], explained: Mapping[str, rules.MapNode], links: tuple[Link, ...]
    ) -> rules.MapNode:
        confirmed = {(l.source, l.target) for l in links}
        children = tuple(
            replace(explained[s.candidate.id], id=s.id, name=s.name, pos=pos)
            for s, pos in zip(steps, rules.grid(len(steps)))
        )
        edges = tuple(
            rules.Edge(a.id, b.id, a.passes, guessed=(a.candidate.id, b.candidate.id) not in confirmed)
            for a, b in zip(steps, steps[1:])
        )

        def parse(data: dict[str, Any]) -> rules.MapNode:
            return rules.MapNode(
                id=feature.id, name=feature.name, tech=data["tech"], summary=data["summary"], pitch=data["pitch"],
                pos=rules.Position(50, 50), why=rules.Why(**data["why"]), children=children, edges=edges, flow=True,
            )

        prompt = f"기능 이름: {feature.name}\n\n" + "\n\n".join(_described(child) for child in children)
        return await self._ask("explain", prompts.FEATURE_SYSTEM, prompt, prompts.FEATURE_SCHEMA, "medium", parse)

    async def _architecture(self, context: str) -> rules.Architecture | None:
        def parse(data: dict[str, Any]) -> rules.Architecture:
            return rules.architecture(
                [rules.Part(p["id"], p["layer"], p["name"], p["tech"], p["summary"]) for p in data["parts"]],
                [rules.Link(l["from"], l["to"], l["label"]) for l in data["links"]],
            )

        try:
            return await self._ask(
                "architecture", prompts.ARCHITECTURE_SYSTEM, context, prompts.ARCHITECTURE_SCHEMA, "medium", parse
            )
        except LlmFailed:  # 전체 구조 그림이 없어도 기능 흐름은 보여 준다
            logger.warning("architecture failed")
            return None

    async def _root(self, name: str, texts: Mapping[str, str], features: list[rules.MapNode]) -> rules.MapNode:
        features = [replace(feature, pos=pos) for feature, pos in zip(features, rules.grid(len(features)))]

        def parse(data: dict[str, Any]) -> rules.MapNode:
            return rules.MapNode(
                id="root", name=name, tech=data["tech"], summary=data["summary"],
                pitch=f"{data['pitch'].strip()} {rules.INTRO_BLANK}", pos=rules.Position(50, 50),
                why=rules.Why(**data["why"]), children=tuple(features),
            )

        readme = sorted(
            (p for p in texts if languages.is_readme(PurePosixPath(p))), key=lambda p: (p.count("/"), p)
        )
        prompt = (
            f"저장소 이름: {name}\n\n## README 앞부분\n{texts[readme[0]][:README_CHARS] if readme else '(없음)'}\n\n"
            + "\n\n".join(_described(feature) for feature in features)
        )
        return await self._ask("intro", prompts.ROOT_SYSTEM, prompt, prompts.ROOT_SCHEMA, "medium", parse)


def _described(node: rules.MapNode) -> str:
    path = f" ({node.code.path})" if node.code else ""
    text = f"## {node.name}{path}\n기술: {node.tech}\n{node.summary}\n{node.pitch}"
    if node.children:
        text += "\n단계: " + ", ".join(f"{c.name}({c.summary})" for c in node.children)
    return text
