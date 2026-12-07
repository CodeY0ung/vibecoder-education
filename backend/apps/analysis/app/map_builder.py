"""지도 만들기: 계획 1회 → 기능 설명(병렬) → 영역 설명(병렬) → 전체 소개.

LLM은 후보 번호를 고르고 글을 쓴다. 코드 원문, 줄 범위, 위치, id는 코드가 정한다.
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
from apps.analysis.domain.llm import Effort, LlmRequest
from apps.analysis.domain.outline import Outline, Symbol

logger = logging.getLogger(__name__)

TREE_CHARS = 30_000
CODE_CHARS = 100_000
README_CHARS = 4_000
SUPPLEMENT_FILES = 5  # 파서가 없는 언어에서 심볼을 보완할 파일 수
SUPPLEMENT_BELOW = 8  # 후보가 이보다 적을 때만 보완한다
_UNUSABLE = "AI가 지도를 만들지 못했습니다. 잠시 후 다시 시도해 주세요."

Parsed = TypeVar("Parsed")


@dataclass(frozen=True)
class _Feature:
    id: str
    name: str
    candidate: Candidate


@dataclass(frozen=True)
class _Area:
    id: str
    name: str
    features: tuple[_Feature, ...]
    edges: tuple[rules.Edge, ...]


class MapBuilder:
    def __init__(self, gateway: LlmGateway) -> None:
        self._gateway = gateway

    async def build(
        self, folder: Path, outline: Outline, name: str, on_step: Callable[[int], None] = lambda _: None
    ) -> rules.MapNode:
        texts = {item.path: (folder / item.path).read_text(encoding="utf-8") for item in outline.files}
        outline = await self._supplement(outline, texts)
        found = snippets.build_candidates(outline, texts)
        if not found:
            raise LlmFailed("설명할 코드를 찾지 못했습니다. 소스 코드가 있는 저장소인지 확인해 주세요.")

        areas, area_edges = await self._plan(name, outline, texts, found)
        on_step(2)
        leaves = iter(await asyncio.gather(*(self._leaf(f, texts) for area in areas for f in area.features)))

        groups = []
        for area in areas:
            children = [leaf for leaf in (next(leaves) for _ in area.features) if leaf is not None]
            if children:
                groups.append((area, children))
        if not groups:
            raise LlmFailed(_UNUSABLE)

        areas_built = await asyncio.gather(*(self._group(area, children) for area, children in groups))
        return await self._root(name, texts, areas_built, area_edges)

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

    async def _plan(
        self, name: str, outline: Outline, texts: Mapping[str, str], found: tuple[Candidate, ...]
    ) -> tuple[tuple[_Area, ...], tuple[rules.Edge, ...]]:
        by_id = {c.id: c for c in found}

        def parse(data: dict[str, Any]) -> tuple[tuple[_Area, ...], tuple[rules.Edge, ...]]:
            areas, area_ids, used_candidates, used_area_ids = [], {}, set(), set()
            leaves = 0
            for number, raw in enumerate(data["areas"][: rules.MAX_AREAS], 1):
                # 남은 노드 예산: 루트 1, 앞 영역들, 이번 영역 1을 뺀 만큼만 기능을 담는다
                room = min(rules.MAX_FEATURES, rules.MAX_LEAVES - leaves, rules.MAX_NODES - 1 - len(areas) - 1 - leaves)
                features, ids, used_ids = [], {}, set()
                for index, item in enumerate(raw["features"], 1):
                    candidate = by_id.get(item["candidate"])
                    if len(features) >= room or candidate is None or candidate.id in used_candidates:
                        continue
                    used_candidates.add(candidate.id)
                    new_id = rules.node_id(item["id"], f"feature-{index}", used_ids)
                    ids[item["id"]] = new_id
                    features.append(_Feature(new_id, item["name"].strip() or candidate.name, candidate))
                if not features:
                    continue
                leaves += len(features)
                area_id = rules.node_id(raw["id"], f"area-{number}", used_area_ids)
                area_ids[raw["id"]] = area_id
                edges = rules.edges_between(((e["source"], e["target"], e["label"]) for e in raw["edges"]), ids)
                areas.append(_Area(area_id, raw["name"].strip() or area_id, tuple(features), edges))
            if not areas:
                raise ValueError("candidates에 있는 번호를 고른 영역이 하나도 없음")
            raw_edges = ((e["source"], e["target"], e["label"]) for e in data["edges"])
            return tuple(areas), rules.edges_between(raw_edges, area_ids)

        prompt = self._plan_prompt(name, outline, texts, found)
        return await self._ask("map-plan", prompts.PLAN_SYSTEM, prompt, prompts.PLAN_SCHEMA, "high", parse)

    def _plan_prompt(
        self, name: str, outline: Outline, texts: Mapping[str, str], found: tuple[Candidate, ...]
    ) -> str:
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
        return (
            f"저장소 이름: {name}\n\n## 파일 목록 (중요한 순서)\n" + "\n".join(tree)
            + f"\n\n## candidates\n{listing}\n\n## 주요 파일 내용\n" + "\n".join(bodies)
        )

    # 설명

    async def _leaf(self, feature: _Feature, texts: Mapping[str, str]) -> rules.MapNode | None:
        candidate = feature.candidate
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
                id=feature.id, name=feature.name, tech=data["tech"], summary=data["summary"], pitch=data["pitch"],
                pos=rules.Position(50, 50), why=rules.Why(**data["why"]), code=code,
            )

        header = snippets.numbered(text, 1, min(20, start - 1)) if start > 1 else ""
        prompt = (
            f"파일: {candidate.path}\n기능 이름: {feature.name}\n"
            + (f"\n## 파일 앞부분 (참고용)\n{header}\n" if header else "")
            + f"\n## 설명할 코드 ({start}~{end}줄)\n{snippets.numbered(text, start, end)}"
        )
        try:
            return await self._ask("explain", prompts.LEAF_SYSTEM, prompt, prompts.LEAF_SCHEMA, "medium", parse)
        except LlmFailed:  # 한 기능이 실패해도 나머지 지도는 만든다
            logger.warning("explain failed")
            return None

    async def _group(self, area: _Area, children: list[rules.MapNode]) -> rules.MapNode:
        ids = {child.id for child in children}
        children = [replace(child, pos=pos) for child, pos in zip(children, rules.grid(len(children)))]
        edges = tuple(e for e in area.edges if e.source in ids and e.target in ids)

        def parse(data: dict[str, Any]) -> rules.MapNode:
            return rules.MapNode(
                id=area.id, name=area.name, tech=data["tech"], summary=data["summary"], pitch=data["pitch"],
                pos=rules.Position(50, 50), why=rules.Why(**data["why"]), children=tuple(children), edges=edges,
            )

        prompt = f"영역 이름: {area.name}\n\n" + "\n\n".join(_described(child) for child in children)
        return await self._ask("explain", prompts.GROUP_SYSTEM, prompt, prompts.GROUP_SCHEMA, "medium", parse)

    async def _root(
        self, name: str, texts: Mapping[str, str], areas: list[rules.MapNode], edges: tuple[rules.Edge, ...]
    ) -> rules.MapNode:
        ids = {area.id for area in areas}
        areas = [replace(area, pos=pos) for area, pos in zip(areas, rules.grid(len(areas)))]
        edges = tuple(e for e in edges if e.source in ids and e.target in ids)

        def parse(data: dict[str, Any]) -> rules.MapNode:
            return rules.MapNode(
                id="root", name=name, tech=data["tech"], summary=data["summary"],
                pitch=f"{data['pitch'].strip()} {rules.INTRO_BLANK}", pos=rules.Position(50, 50),
                why=rules.Why(**data["why"]), children=tuple(areas), edges=edges,
            )

        readme = sorted(
            (p for p in texts if languages.is_readme(PurePosixPath(p))), key=lambda p: (p.count("/"), p)
        )
        prompt = (
            f"저장소 이름: {name}\n\n## README 앞부분\n{texts[readme[0]][:README_CHARS] if readme else '(없음)'}\n\n"
            + "\n\n".join(_described(area) for area in areas)
        )
        return await self._ask("intro", prompts.ROOT_SYSTEM, prompt, prompts.ROOT_SCHEMA, "medium", parse)


def _described(node: rules.MapNode) -> str:
    path = f" ({node.code.path})" if node.code else ""
    text = f"## {node.name}{path}\n기술: {node.tech}\n{node.summary}\n{node.pitch}"
    if node.children:
        text += "\n기능: " + ", ".join(f"{c.name}({c.summary})" for c in node.children)
    return text
