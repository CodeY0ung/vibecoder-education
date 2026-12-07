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


def listed(prompt: str) -> dict[str, str]:
    """계획 지시문의 candidates 목록: 함수 이름 -> 번호"""
    return {name: cid for cid, name in re.findall(r"^(u\d+) [^:\n]+:\d+-\d+ (\w+)$", prompt, re.M)}


def bundled(prompt: str) -> dict[str, tuple[str, int, int]]:
    """추적 지시문의 코드 조각: 함수 이름 -> (번호, 첫 줄, 마지막 줄)"""
    found = {}
    for block in prompt.split("### ")[1:]:
        header, *lines = block.strip().split("\n")
        cid, name = header.split(" ")[0], header.rsplit("(", 1)[1].rstrip(")")
        numbers = [int(line.split("|")[0]) for line in lines if "|" in line]
        found[name] = (cid, numbers[0], numbers[-1])
    return found


def step(units, name, label=None, first=None, branches=()):
    cid, start, end = units.get(name, (name, 1, 2))
    line = start if first is None else first
    return {"unit": cid, "name": label or name, "receives": f"{cid}에서 받음", "does": f"{cid}가 처리한다",
            "passes": f"{name} 결과", "branches": list(branches),
            "lines": [{"from": line, "to": line + 1, "title": "t", "body": "b", "kind": "change"}]}


def trace_answer(prompt: str) -> dict:
    units = bundled(prompt)
    return {"segments": [
        {"from": "실패", "to": "화면", "failure": True, "steps": [step(units, "join", "오류", branches=["가득 차면 거절"])]},
        {"from": "입력", "to": "저장", "failure": False,
         "steps": [step(units, "main", "시작"), step(units, "join", "참여"), step(units, "u999"),
                   step(units, "join", "범위 밖", first=900)]},
    ]}


TALK = {"tech": "Python", "summary": "s", "definition": "모임에 참여하는 흐름입니다.", "flow": ["값을 받습니다.", "저장합니다."],
        "why": WHY, "caution": "저장 전에 확인합니다."}
ARCHITECTURE = {
    "parts": [{"id": "db", "layer": 9, "name": "DB", "tech": "t", "summary": "s"},
              {"id": "api", "layer": 2, "name": "서버", "tech": "t", "summary": "s"}],
    "links": [{"from": "api", "to": "db", "label": "SQL"}, {"from": "api", "to": "ghost", "label": "없음"}],
}


class FakeLlm(LlmClient):
    def __init__(self, trace=trace_answer, talk=TALK, architecture=ARCHITECTURE):
        self.requests, self.trace, self.talk, self.architecture = [], trace, talk, architecture

    async def generate(self, request):
        self.requests.append(request)
        if request.feature == "map-plan":
            names = listed(request.prompt)
            data = {"features": [{"id": "Join Group!", "name": "모임 참여", "starts": [names["main"], "u999"]},
                                 {"id": "none", "name": "없음", "starts": ["u999"]}]}
        elif request.feature == "trace":
            data = self.trace(request.prompt)
        elif request.feature == "architecture":
            data = self.architecture
        else:
            data = self.talk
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
    [feature] = data["children"]
    assert (feature["id"], feature["flow"]) == ("join-group", True)
    assert feature["pitch"] == "모임에 참여하는 흐름입니다.\n\n1. 값을 받습니다.\n2. 저장합니다.\n\n헷갈리기 쉬운 점: 저장 전에 확인합니다."
    # 없는 조각과 조각 밖의 줄은 버리고, 실패 길은 성공 길 뒤에 둔다
    assert [c["name"] for c in feature["children"]] == ["시작", "참여", "오류"]
    assert [(g["from"], g["failure"], g["steps"]) for g in feature["segments"]] == [
        ("입력", False, ["s1", "s2"]), ("실패", True, ["s3"]),
    ]
    # main은 join의 모듈을 가져오지만 부르지 않아 추정이다. 성공 길과 실패 길 사이에는 연결이 없다
    assert [(e["from"], e["to"], e["guessed"]) for e in feature["edges"]] == [("s1", "s2", True)]
    assert feature["children"][2]["io"]["branches"] == ["가득 차면 거절"]
    assert feature["children"][0]["io"]["receives"] == "main에서 받음"  # 조각 번호는 함수 이름으로
    for leaf in feature["children"]:
        code = leaf["code"]
        shown = code["source"].split("\n")
        original = (tmp_path / code["path"]).read_text(encoding="utf-8").split("\n")
        assert shown == original[code["startLine"] - 1 : code["startLine"] - 1 + len(shown)]
        assert len(shown) <= 80
        last = code["startLine"] + len(shown) - 1
        assert all(code["startLine"] <= n["from"] <= n["to"] <= last for n in code["notes"])
        assert "children" not in leaf and "flow" not in leaf
    assert [p["layer"] for p in data["architecture"]["parts"]] == [2, 3]
    assert data["architecture"]["links"] == [{"from": "api", "to": "db", "label": "SQL"}]
    assert data["questions"] == [] and data["inferred"] is True
    assert not any("test_main" in r.prompt for r in client.requests if r.feature == "trace")


def test_spoken_explanation_with_code_names_is_asked_again_once(tmp_path):
    client = FakeLlm(talk={**TALK, "flow": ["join_group()을 부릅니다."]})
    data = MapNodeSchema.dump(build(tmp_path, client))
    asked = [r for r in client.requests if r.feature == "explain"]
    assert len(asked) == 2 and "코드 이름" in asked[1].prompt
    assert data["children"]  # 두 번째 결과는 받아들인다


def test_fails_when_no_flow_can_be_traced_and_never_uses_high_effort(tmp_path):
    client = FakeLlm(trace=lambda prompt: {"segments": []})
    with pytest.raises(LlmFailed):
        build(tmp_path, client)
    assert [r.effort for r in client.requests if r.feature == "trace"] == ["low", "medium"]


def test_map_is_built_without_the_architecture_picture(tmp_path):
    data = MapNodeSchema.dump(build(tmp_path, FakeLlm(architecture={"parts": [], "links": []})))
    assert "architecture" not in data and data["children"]


def test_repository_without_code_fails_without_calling_the_model(tmp_path):
    client = FakeLlm()
    with pytest.raises(LlmFailed):
        build(tmp_path, client, {"README.md": "# 문서만\n"})
    assert client.requests == []


def test_symbols_of_a_language_without_parser_come_from_the_model_and_are_checked(tmp_path):
    code = "proc join() =\n" + "".join(f"  echo {i}\n" for i in range(10)) + "".join("# 여백\n" for _ in range(120))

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
                feature = {"id": "join", "name": "참여", "starts": [names["join"]]}
                return LlmReply(data={"features": [feature]}, input_tokens=1, output_tokens=1)
            if request.feature == "trace":
                self.requests.append(request)
                segment = {"from": "a", "to": "b", "failure": False, "steps": [step(bundled(request.prompt), "join")]}
                return LlmReply(data={"segments": [segment]}, input_tokens=1, output_tokens=1)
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


@pytest.mark.parametrize("start, end, noted, expected", [
    (1, 60, 30, (1, 60)), (1, 200, 100, (97, 176)), (1, 200, 2, (1, 80)), (1, 100, 99, (96, 100)),
])
def test_long_code_is_cut_to_eighty_lines(start, end, noted, expected):
    assert rules.shown_range(start, end, [rules.Note(noted, noted, "t", "b")]) == expected


def test_code_names_are_found_in_spoken_text():
    assert rules.code_names("useAuth.ts의 loginMutation이 access_token을 login()에 넘깁니다") != ()
    assert rules.code_names("DB에서 계정을 찾고 JWT 토큰을 만들어 PostgreSQL에 저장합니다.") == ()


def test_overlapping_notes_are_dropped():
    notes = [rules.Note(1, 3, "a", "b"), rules.Note(3, 4, "c", "d"), rules.Note(5, 6, "e", "f")]
    assert [(n.start, n.end) for n in rules.clean_notes(notes, 1, 10)] == [(1, 3), (5, 6)]
