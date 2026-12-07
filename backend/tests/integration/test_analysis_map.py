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


def step(names, name, passes="", step_id=None, label=None):
    return {"id": step_id or name, "name": label or name, "candidate": names[name][0] if name in names else name, "passes": passes}


ARCHITECTURE = {
    "parts": [{"id": "db", "layer": 9, "name": "DB", "tech": "t", "summary": "s"},
              {"id": "api", "layer": 2, "name": "서버", "tech": "t", "summary": "s"}],
    "links": [{"from": "api", "to": "db", "label": "SQL"}, {"from": "api", "to": "ghost", "label": "없음"}],
}


class FakeLlm(LlmClient):
    def __init__(self, leaf=leaf_answer, architecture=ARCHITECTURE):
        self.requests, self.leaf, self.architecture = [], leaf, architecture

    async def generate(self, request):
        self.requests.append(request)
        if request.feature == "map-plan":
            names = listed(request.prompt)
            join = [step(names, "main", "요청", "Start!"), step(names, "join", "인원", "join-group", "참여"),
                    step(names, "huge", "", "join-group", "큰 함수"), step(names, "c999")]
            data = {"features": [{"id": "Join Group!", "name": "모임 참여", "steps": join},
                                 {"id": "again", "name": "다시", "steps": [step(names, "join")]},
                                 {"id": "none", "name": "없음", "steps": [step(names, "c999")]}]}
        elif request.feature == "explain" and "설명할 코드" in request.prompt:
            data = self.leaf(request.prompt)
        elif request.feature == "explain":
            data = {"tech": "t", "summary": "s", "pitch": "p", "why": WHY}
        elif request.feature == "architecture":
            data = self.architecture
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
    assert [(f["id"], f["flow"]) for f in data["children"]] == [("join-group", True), ("again", True)]
    join = data["children"][0]
    assert [c["id"] for c in join["children"]] == ["start", "join-group", "join-group-2"]
    # main은 join이 정의된 모듈을 가져오지만 부르지 않으므로 두 연결 모두 추정이다
    assert [(e["from"], e["to"], e["label"], e["guessed"]) for e in join["edges"]] == [
        ("start", "join-group", "요청", True), ("join-group", "join-group-2", "인원", True),
    ]
    assert [p["layer"] for p in data["architecture"]["parts"]] == [2, 3]
    assert data["architecture"]["links"] == [{"from": "api", "to": "db", "label": "SQL"}]
    assert all(15 <= c["pos"][axis] <= 85 for c in join["children"] for axis in "xy")
    for leaf in [leaf for feature in data["children"] for leaf in feature["children"]]:
        code = leaf["code"]
        shown = code["source"].split("\n")
        original = (tmp_path / code["path"]).read_text(encoding="utf-8").split("\n")
        assert shown == original[code["startLine"] - 1 : code["startLine"] - 1 + len(shown)]
        assert len(shown) <= 80
        last = code["startLine"] + len(shown) - 1
        assert all(code["startLine"] <= n["from"] <= n["to"] <= last for n in code["notes"])
        assert "children" not in leaf and "flow" not in leaf
    assert data["questions"] == [] and data["inferred"] is True
    explained = [r for r in client.requests if "설명할 코드" in r.prompt]
    assert len(explained) == 3  # 두 기능이 같이 쓰는 join은 한 번만 설명한다
    assert not any("test_main" in r.prompt for r in explained)


def test_bad_notes_are_retried_with_high_effort_then_the_step_is_dropped(tmp_path):
    def bad(prompt):
        answer = leaf_answer(prompt)
        if "단계 이름: 참여" in prompt:
            answer["notes"] = [{"from": 900, "to": 901, "title": "x", "body": "y"}]
        return answer

    client = FakeLlm(bad)
    data = MapNodeSchema.dump(build(tmp_path, client))
    tried = [r.effort for r in client.requests if "단계 이름: 참여" in r.prompt]
    assert tried == ["medium", "high"]
    assert [[c["name"] for c in f["children"]] for f in data["children"]] == [["main", "큰 함수"]]


def test_map_is_built_without_the_architecture_picture(tmp_path):
    data = MapNodeSchema.dump(build(tmp_path, FakeLlm(architecture={"parts": [], "links": []})))
    assert "architecture" not in data and data["children"]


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
                feature = {"id": "join", "name": "참여", "steps": [step(names, "join")]}
                return LlmReply(data={"features": [feature]}, input_tokens=1, output_tokens=1)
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
