"""지도 만들기. LLM은 정해 둔 답을 돌려주는 대체 구현을 쓴다."""
import asyncio
import re
import zipfile
from threading import Event

import pytest

from apps.analysis.adapter.inbound.schemas import AnalysisSchema, MapNodeSchema
from apps.analysis.adapter.outbound.temp_workspace import TempWorkspace
from apps.analysis.adapter.outbound.tree_sitter_parser import TreeSitterParser
from apps.analysis.adapter.outbound.zip_extractor import ZipExtractor
from apps.analysis.app.job_service import JobService
from apps.analysis.app.llm_gateway import LlmGateway
from apps.analysis.app.map_builder import MapBuilder
from apps.analysis.app.outline_builder import OutlineBuilder
from apps.analysis.app.ports.output import LlmClient
from apps.analysis.domain import map as rules
from apps.analysis.domain.errors import LlmFailed
from apps.analysis.domain.limits import Limits
from apps.analysis.domain.llm import LlmReply

WHY = {"choice": "선택", "alternative": "대안", "limit": "한계"}


def function(name: str, lines: int) -> str:
    return f"def {name}():\n" + "".join(f"    step{i} = {i}\n" for i in range(lines - 2)) + "    return 1\n"


SOURCES = {
    "app/main.py": "from app.service import join\n\n\n" + function("main", 10),
    "app/service.py": function("join", 12),
    "app/long.py": function("huge", 120),
    "tests/test_main.py": function("test_main", 10),
}


def listed(prompt: str) -> dict[str, tuple[str, int, int]]:
    """계획 지시문의 candidates 목록: 이름 -> (번호, 시작, 끝)"""
    found = re.findall(r"^(c\d+) [^:\n]+:(\d+)-(\d+) (\w+)$", prompt, re.M)
    return {name: (cid, int(start), int(end)) for cid, start, end, name in found}


def leaf_answer(prompt: str) -> dict:
    start, end = map(int, re.search(r"설명할 코드 \((\d+)~(\d+)줄\)", prompt).groups())
    notes = [{"from": start + i * 2, "to": start + i * 2 + 1, "title": f"t{i}", "body": "b"} for i in range(3)]
    return {"tech": "Python", "summary": "s", "pitch": "p", "why": WHY, "show_from": start, "show_to": end, "notes": notes}


class FakeLlm(LlmClient):
    def __init__(self, leaf=leaf_answer):
        self.requests, self.leaf = [], leaf

    async def generate(self, request):
        self.requests.append(request)
        if request.feature == "map-plan":
            names = listed(request.prompt)
            features = [{"id": "Join Group!", "name": "참여", "candidate": names["join"][0]},
                        {"id": "join-group", "name": "큰 함수", "candidate": names["huge"][0]},
                        {"id": "ghost", "name": "없는 후보", "candidate": "c999"}]
            data = {
                "areas": [
                    {"id": "api", "name": "요청", "features": [{"id": "entry", "name": "시작", "candidate": names["main"][0]}], "edges": []},
                    {"id": "core", "name": "규칙", "features": features,
                     "edges": [{"source": "Join Group!", "target": "join-group", "label": "부른다"},
                               {"source": "Join Group!", "target": "ghost", "label": "없음"}]},
                ],
                "edges": [{"source": "api", "target": "core", "label": "호출"}, {"source": "api", "target": "db", "label": "저장"}],
            }
        elif request.feature == "explain" and "설명할 코드" in request.prompt:
            data = self.leaf(request.prompt)
        elif request.feature == "explain":
            data = {"tech": "t", "summary": "s", "pitch": "p", "why": WHY}
        else:
            data = {"tech": "Python", "summary": "s", "pitch": "모임 서비스입니다.", "why": WHY}
        return LlmReply(data=data, input_tokens=10, output_tokens=5)


def build(tmp_path, client, sources=SOURCES):
    for name, text in sources.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    outline = OutlineBuilder(TreeSitterParser()).build(tmp_path, tuple(sorted(sources)), Event())
    builder = MapBuilder(LlmGateway(client, 200_000, 4, 10))
    return asyncio.run(builder.build(tmp_path, outline, "demo"))


def test_map_follows_the_api_conditions(tmp_path):
    client = FakeLlm()
    data = MapNodeSchema.dump(build(tmp_path, client))

    assert data["id"] == "root" and data["name"] == "demo" and data["pitch"].endswith(rules.INTRO_BLANK)
    assert data["edges"] == [{"from": "api", "to": "core", "label": "호출"}]
    core = data["children"][1]
    assert [c["id"] for c in core["children"]] == ["join-group", "join-group-2"]
    assert core["edges"] == [{"from": "join-group", "to": "join-group-2", "label": "부른다"}]
    assert all(15 <= c["pos"][axis] <= 85 for c in core["children"] for axis in "xy")
    leaves = [leaf for area in data["children"] for leaf in area["children"]]
    for leaf in leaves:
        code = leaf["code"]
        shown = code["source"].split("\n")
        original = (tmp_path / code["path"]).read_text(encoding="utf-8").split("\n")
        assert shown == original[code["startLine"] - 1 : code["startLine"] - 1 + len(shown)]
        assert len(shown) <= 80
        last = code["startLine"] + len(shown) - 1
        assert all(code["startLine"] <= n["from"] <= n["to"] <= last for n in code["notes"])
        assert "children" not in leaf
    assert data["questions"] == [] and data["inferred"] is True
    assert not any("test_main" in r.prompt for r in client.requests if "설명할 코드" in r.prompt)


def test_bad_notes_are_retried_with_high_effort_then_the_feature_is_dropped(tmp_path):
    def bad(prompt):
        answer = leaf_answer(prompt)
        if "기능 이름: 참여" in prompt:
            answer["notes"] = [{"from": 900, "to": 901, "title": "x", "body": "y"}]
        return answer

    client = FakeLlm(bad)
    data = MapNodeSchema.dump(build(tmp_path, client))
    tried = [r.effort for r in client.requests if "기능 이름: 참여" in r.prompt]
    assert tried == ["medium", "high"]
    assert [c["name"] for c in data["children"][1]["children"]] == ["큰 함수"]


def test_fails_when_no_feature_can_be_explained(tmp_path):
    client = FakeLlm(lambda prompt: {"nothing": True})
    with pytest.raises(LlmFailed):
        build(tmp_path, client)


def test_repository_without_code_fails_without_calling_the_model(tmp_path):
    client = FakeLlm()
    with pytest.raises(LlmFailed):
        build(tmp_path, client, {"README.md": "# 문서만\n"})
    assert client.requests == []


def test_symbols_of_a_language_without_parser_come_from_the_model_and_are_checked(tmp_path):
    code = "proc join() =\n" + "".join(f"  echo {i}\n" for i in range(10)) + "".join("# 여백\n" for _ in range(90))

    class Supplement(FakeLlm):
        async def generate(self, request):
            if request.feature == "symbols":
                self.requests.append(request)
                found = [{"name": "join", "start_line": 1, "end_line": 11},
                         {"name": "invented", "start_line": 20, "end_line": 30}]
                return LlmReply(data={"symbols": found}, input_tokens=1, output_tokens=1)
            if request.feature == "map-plan":
                self.requests.append(request)
                names = listed(request.prompt)
                assert set(names) == {"join"}  # 이름이 그 줄에 없는 것은 버린다
                feature = {"id": "join", "name": "참여", "candidate": names["join"][0]}
                area = {"id": "core", "name": "규칙", "features": [feature], "edges": []}
                return LlmReply(data={"areas": [area], "edges": []}, input_tokens=1, output_tokens=1)
            return await super().generate(request)

    client = Supplement()
    data = MapNodeSchema.dump(build(tmp_path, client, {"src/group.nim": code}))
    assert data["children"][0]["children"][0]["code"]["source"].startswith("proc join() =")
    assert [r.effort for r in client.requests if r.feature == "symbols"] == ["low"]


def test_upload_job_ends_done_with_the_analysis(tmp_path):
    async def scenario():
        workspace = TempWorkspace(tmp_path / "jobs")
        service = JobService(
            None, ZipExtractor(Limits()), OutlineBuilder(TreeSitterParser()), workspace, Limits(),
            mapper=MapBuilder(LlmGateway(FakeLlm(), 200_000, 4, 10)),
        )
        job_id, archive = service.reserve_upload()
        with zipfile.ZipFile(archive, "w") as file:
            for name, text in SOURCES.items():
                file.writestr(name, text)
        job = await service.submit_upload(job_id, "demo.zip")
        while job.status in ("queued", "running"):
            await asyncio.sleep(0.01)
        return job, workspace.job_ids()

    job, folders = asyncio.run(scenario())
    assert (job.status, job.step, job.error, folders) == ("done", 2, None, [])
    data = AnalysisSchema.dump(job.result)
    assert data["source"] == {"type": "zip", "name": "demo.zip", "url": None, "private": True}
    assert data["map"]["name"] == "demo" and data["interview"] == [] and "createdAt" in data


@pytest.mark.parametrize("span, expected",[((1, 120), (1, 80)), ((30, 60), (30, 60)), ((10, 119), (10, 89))])
def test_long_code_is_cut_to_eighty_lines(span, expected):
    assert rules.window(1, 120, *span) == expected


def test_overlapping_notes_are_dropped():
    notes = [rules.Note(1, 3, "a", "b"), rules.Note(3, 4, "c", "d"), rules.Note(5, 6, "e", "f")]
    assert [(n.start, n.end) for n in rules.clean_notes(notes, 1, 10)] == [(1, 3), (5, 6)]
