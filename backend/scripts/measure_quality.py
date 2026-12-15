"""분석 품질 측정. 기준 저장소를 정해 둔 커밋으로 여러 번 분석해 시간, 근거 비율, 확인되지 않은 이유를 센다.

실행 (backend 폴더에서):
    .venv/Scripts/python scripts/measure_quality.py --runs 3
    .venv/Scripts/python scripts/measure_quality.py --runs 1 --only itsdangerous

- LLM 연결은 서비스와 같이 .env의 LLM_PROVIDER를 따른다 (anthropic 또는 claude-cli).
- 저장소는 GitHub API가 아니라 codeload에서 커밋 zip을 한 번만 받는다. 시간당 60번 한도에 걸리지 않는다.
- 분석 대상 코드는 읽기만 한다. 설치하거나 실행하지 않는다.
- 결과는 backend/data/measure/<시각>/ 에 남는다 (gitignore). summary.csv는 실행마다 한 줄,
  steps-*.json은 사람이 채점할 단계 목록이다.
"""
import argparse
import asyncio
import csv
import json
import statistics
import sys
import tempfile
import time
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path
from threading import Event

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from apps.analysis.adapter.inbound.map_schemas import MapNodeSchema  # noqa: E402
from apps.analysis.adapter.inbound.question_schemas import InterviewItemSchema  # noqa: E402
from apps.analysis.adapter.outbound.language_pack_parser import LanguagePackParser  # noqa: E402
from apps.analysis.adapter.outbound.tree_sitter_parser import TreeSitterParser  # noqa: E402
from apps.analysis.adapter.outbound.zip_extractor import ZipExtractor  # noqa: E402
from apps.analysis.app.llm_gateway import LlmGateway  # noqa: E402
from apps.analysis.app.map_builder import VERDICTS, MapBuilder  # noqa: E402
from apps.analysis.app.outline_builder import OutlineBuilder  # noqa: E402
from apps.analysis.app.ports.output import LlmClient  # noqa: E402
from apps.analysis.dependencies import CLI_PARALLEL, build_llm_client  # noqa: E402
from apps.analysis.domain.limits import Limits  # noqa: E402
from apps.analysis.domain.llm import LlmReply, LlmRequest  # noqa: E402
from core.config import get_settings  # noqa: E402

# 기준 저장소. 커밋을 고정해야 다른 날 잰 숫자와 비교할 수 있다 (2026-12-15에 고름)
REPOS = {
    # 사용자의 프로젝트와 같은 서비스 형태(화면, 서버, 저장소)만 둔다 (2026-12-15에 바꿈)
    "fastapi-template": ("fastapi/full-stack-fastapi-template", "a79cf1cd4c4b3884b24a9361844726736ae423fb"),  # FastAPI + React
    "taxonomy": ("shadcn-ui/taxonomy", "298a8857c7128a0d121e7f699dfd729f23b3966d"),  # Next.js + Prisma
    "subscription": ("vercel/nextjs-subscription-payments", "bdd0813206e47e6b218d42f15a7976c8a0d3c3eb"),  # Next.js + Supabase + Stripe
    "proshop": ("bradtraversy/proshop_mern", "1d20b5b09e796e2f00779306c390360e9e573276"),  # Express + React + MongoDB
    "golang-realworld": ("gothinkster/golang-gin-realworld-example-app", "de2be2ab883217c609a22b3872f200d9fad9cfb9"),  # Go 서버
}
FIELDS = [
    "repo", "run", "provider", "error", "files", "sources", "seconds", "features", "steps", "proven_share",
    "edges", "guessed_share", "features_proven",
    *VERDICTS, "llm_calls", "llm_failures", "llm_retries", "input_tokens", "output_tokens",
]
TARGET_SECONDS = 180
TARGET_SHARE = 0.8


class Counting(LlmClient):
    """재시도 호출 수를 센다."""

    def __init__(self, inner: LlmClient) -> None:
        self._inner = inner
        self.retries = 0

    async def generate(self, request: LlmRequest) -> LlmReply:
        self.retries += request.retry
        return await self._inner.generate(request)


def download(repo: str, commit: str, cache: Path) -> Path:
    archive = cache / f"{repo.replace('/', '__')}-{commit[:12]}.zip"
    if not archive.exists():
        url = f"https://codeload.github.com/{repo}/zip/{commit}"
        with urllib.request.urlopen(url, timeout=120) as response:  # noqa: S310 (정해 둔 주소)
            archive.write_bytes(response.read())
    return archive


async def measure(key: str, run: int, archive: Path, out: Path) -> dict:
    limits = Limits()
    parallel = CLI_PARALLEL if get_settings().llm_provider == "claude-cli" else limits.llm_parallel
    client = Counting(build_llm_client())
    gateway = LlmGateway(client, limits.llm_input_chars, parallel, limits.llm_seconds)
    report: list[tuple[str, str, str]] = []
    row = {"repo": key, "run": run, "provider": get_settings().llm_provider, "error": ""}
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="vibeon-measure-") as folder:
        root_dir = Path(folder)
        try:
            collection = ZipExtractor(limits).extract(archive, root_dir, Event(), strip_root=True)
            outline = OutlineBuilder(TreeSitterParser(fallback=LanguagePackParser())).build(
                root_dir, collection.files, Event()
            )
            row |= {"files": len(collection.files), "sources": collection.source_files}
            root, interview = await MapBuilder(gateway).build(root_dir, outline, key, report=report)
        except Exception as error:  # 측정은 실패도 한 줄로 남긴다
            row["error"] = f"{type(error).__name__}: {error}"
            root, interview = None, ()
    row["seconds"] = round(time.monotonic() - started, 1)

    verdicts = {(feature, step): verdict for feature, step, verdict in report}
    counts = Counter(verdict for _, _, verdict in report)
    steps = []
    for feature in root.children if root else ():
        for step in feature.children:
            code = step.code
            steps.append({
                "feature": feature.name, "id": step.id, "name": step.name, "does": step.summary,
                "path": code.path if code else None,
                "lines": [code.start_line, code.start_line + code.source.count("\n")] if code else None,
                "code": code.source if code else None,
                "verdict": verdicts.get((feature.id, step.id), "unknown"),
                "human": None,  # 사람이 채점: correct, wrong, partly
            })
    (out / f"steps-{key}-{run}.json").write_text(json.dumps(steps, ensure_ascii=False, indent=1), encoding="utf-8")
    # 기능 설명과 선택 이유는 단계 설명만 보고 만든다. 단계 설명에 없는 사실이 섞였는지 사람이 볼 수 있게 남긴다
    features = [
        {"name": node.name, "summary": node.summary, "pitch": node.pitch,
         "why": vars(node.why) if node.why else None, "inferred": node.inferred,
         "steps": [step.summary for step in node.children or ()], "human": None}
        for node in ((root, *root.children) if root else ())
    ]
    (out / f"features-{key}-{run}.json").write_text(json.dumps(features, ensure_ascii=False, indent=1), encoding="utf-8")
    if root:  # 화면의 "분석 결과 파일 불러오기 (개발용)"로 열 수 있는 형식
        result = {"map": MapNodeSchema.dump(root), "interview": [
            InterviewItemSchema.model_validate(item).model_dump(mode="json", by_alias=True) for item in interview
        ]}
        (out / f"result-{key}-{run}.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")

    judged = sum(counts[v] for v in VERDICTS if v != "feature_failed")
    edges = [e for feature in (root.children if root else ()) for e in (feature.edges or ())]
    usage = gateway.usage.values()
    row |= {
        "features": len(root.children) if root else 0,
        "features_proven": sum(not f.inferred for f in root.children) if root else 0,
        "steps": judged,
        "proven_share": round((counts["proven"] + counts["repaired"]) / judged, 3) if judged else 0,
        "edges": len(edges),
        "guessed_share": round(sum(e.guessed for e in edges) / len(edges), 3) if edges else 0,
        **{v: counts[v] for v in VERDICTS},
        "llm_calls": sum(u.calls for u in usage),
        "llm_failures": sum(u.failures for u in usage),
        "llm_retries": client.retries,
        "input_tokens": sum(u.input_tokens for u in usage),
        "output_tokens": sum(u.output_tokens for u in usage),
    }
    return row


def summarize(rows: list[dict]) -> str:
    lines = [
        "| 저장소 | 횟수 | 시간(초) 평균 [최소~최대] | 근거 비율 평균 [최소~최대] | 단계 수 평균 | 추측 연결 | 확인된 기능 | 실패 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for key in dict.fromkeys(r["repo"] for r in rows):
        mine = [r for r in rows if r["repo"] == key and not r["error"]]
        failed = sum(1 for r in rows if r["repo"] == key and r["error"])
        if not mine:
            lines.append(f"| {key} | 0 | - | - | - | - | - | {failed} |")
            continue
        sec = [r["seconds"] for r in mine]
        share = [r["proven_share"] for r in mine]
        lines.append(
            f"| {key} | {len(mine)} | {statistics.mean(sec):.0f} [{min(sec):.0f}~{max(sec):.0f}] "
            f"| {statistics.mean(share):.0%} [{min(share):.0%}~{max(share):.0%}] "
            f"| {statistics.mean(r['steps'] for r in mine):.0f} "
            f"| {statistics.mean(r['guessed_share'] for r in mine):.0%} "
            f"| {sum(r['features_proven'] for r in mine)}/{sum(r['features'] for r in mine)} | {failed} |"
        )
    ok = [r for r in rows if not r["error"]]
    if ok:
        total = Counter()
        for r in ok:
            total.update({v: r[v] for v in VERDICTS})
        judged = sum(total[v] for v in VERDICTS if v != "feature_failed")
        lines.append("")
        lines.append(
            "확인되지 않은 이유 (전체 단계 기준): "
            + ", ".join(f"{v} {total[v]} ({total[v] / judged:.0%})" for v in VERDICTS if v not in ("proven", "repaired", "feature_failed"))
            + f" / 다시 써서 확인 {total['repaired']} ({total['repaired'] / judged:.0%})"
            + f" / 기능 추적 실패는 기능 수 {total['feature_failed']}"
        )
        lines.append(
            f"목표: 시간 {TARGET_SECONDS}초 이내 {sum(r['seconds'] <= TARGET_SECONDS for r in ok)}/{len(ok)}, "
            f"근거 {TARGET_SHARE:.0%} 이상 {sum(r['proven_share'] >= TARGET_SHARE for r in ok)}/{len(ok)}"
        )
    return "\n".join(lines)


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--only", nargs="*", choices=list(REPOS), help="일부 저장소만")
    parser.add_argument("--out", type=Path, default=BACKEND / "data" / "measure")
    args = parser.parse_args()

    out = args.out / datetime.now().strftime("%Y%m%d-%H%M%S")
    cache = args.out / "cache"
    out.mkdir(parents=True)
    cache.mkdir(parents=True, exist_ok=True)
    keys = args.only or list(REPOS)
    archives = {key: download(*REPOS[key], cache) for key in keys}

    rows = []
    with (out / "summary.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, restval="", extrasaction="ignore")
        writer.writeheader()
        # 한 번에 한 건씩 돌린다. 동시에 돌리면 서로 시간을 잡아먹는다
        for run in range(1, args.runs + 1):
            for key in keys:
                row = await measure(key, run, archives[key], out)
                rows.append(row)
                writer.writerow(row)
                file.flush()
                print(
                    f"[{key} #{run}] {row['seconds']}초, 근거 {row.get('proven_share', 0):.0%}, "
                    f"단계 {row.get('steps', 0)} {row['error']}",
                    flush=True,
                )
    text = summarize(rows)
    (out / "summary.md").write_text(text + "\n", encoding="utf-8")
    print(f"\n{text}\n\n결과 폴더: {out}")


if __name__ == "__main__":
    asyncio.run(main())
