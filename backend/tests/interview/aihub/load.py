"""AI Hub "채용면접 인터뷰 데이터"(dataSetSn=71592) 라벨을 읽는다. 윤성혜 담당

원본은 저장소에 넣지 않는다(공개 저장소, AI Hub 재배포 금지). 위치는 아래 순서로 찾는다.
  1. --dir 인자  2. 환경 변수 AIHUB_INTERVIEW_DIR  3. ~/Datasets/aihub-interview
만든 파일은 backend/data/aihub/(커밋 제외 폴더)에만 쓴다.
"""
import json
import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DIR = Path.home() / "Datasets" / "aihub-interview"
OUT_DIR = Path(__file__).resolve().parents[3] / "data" / "aihub"


@dataclass(frozen=True)
class Record:
    occupation: str
    experience: str
    question: str
    answer: str
    summary: str
    seconds: float | None  # 답변 음성 길이
    audio: Path | None     # 답변 음성 파일(있으면)


def data_dir(given: str | None = None) -> Path:
    found = Path(given or os.environ.get("AIHUB_INTERVIEW_DIR") or DEFAULT_DIR).expanduser()
    if not found.is_dir():
        raise SystemExit(f"데이터 폴더가 없습니다: {found} (AI Hub에서 받아 이 위치에 풀어 주세요)")
    return found


def _text(node) -> str:
    if isinstance(node, str):
        return node.strip()
    if isinstance(node, dict):
        return _text(node.get("text", ""))
    return ""


def _number(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _audio(root: Path, label: Path, raw: dict) -> Path | None:
    """라벨에 적힌 audioPath를 받은 폴더 안에서 찾는다. 같은 이름의 wav가 어디 있든 찾는다."""
    path = str(raw.get("audioPath") or "")
    if not path:
        return None
    name = Path(path.replace("\\", "/")).name
    for guess in (root / path.lstrip("/\\"), label.with_name(name)):
        if guess.is_file():
            return guess
    return _wav_index(root).get(name)


_WAVS: dict[Path, dict[str, Path]] = {}


def _wav_index(root: Path) -> dict[str, Path]:
    if root not in _WAVS:
        _WAVS[root] = {p.name: p for p in root.rglob("*.wav")}
    return _WAVS[root]


def parse(root: Path, label: Path, find_audio: bool = False) -> Record | None:
    try:
        doc = json.loads(label.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    data = doc.get("dataSet") if isinstance(doc, dict) else None
    if not isinstance(data, dict):
        return None
    info = data.get("info") or {}
    answer_node = data.get("answer") or {}
    question, answer = _text((data.get("question") or {}).get("raw")), _text(answer_node.get("raw"))
    if not question or not answer:
        return None
    raw = ((doc.get("rawDataInfo") or {}).get("answer")) or {}
    return Record(
        occupation=str(info.get("occupation") or ""),
        experience=str(info.get("experience") or ""),
        question=question,
        answer=answer,
        summary=_text(answer_node.get("summary")),
        seconds=_number(raw.get("duration")),
        audio=_audio(root, label, raw) if find_audio else None,
    )


def records(root: Path, occupation: str = "ICT", limit: int = 0, audio: bool = False) -> list[Record]:
    """직군이 맞는 라벨을 이름순으로 읽는다. occupation이 빈 문자열이면 전부. audio면 음성 파일도 찾는다."""
    found = []
    for label in sorted(root.rglob("*.json")):
        record = parse(root, label, audio)
        if record and (not occupation or record.occupation.lower() == occupation.lower()):
            if audio and not record.audio:
                continue
            found.append(record)
            if limit and len(found) >= limit:
                break
    return found
