"""SQLite DB 파일을 백업한다. 박소연 담당. 사용법은 같은 폴더의 README.md.

    python backup.py --source <DB 폴더> --dest <백업 폴더> [--keep 14]

- 서버가 DB를 쓰는 중에도 깨지지 않게 파일 복사 대신 SQLite 백업 기능을 쓴다.
- 백업본은 무결성을 검사하고, 소유자만 읽게(0600) 한다.
- 파일마다 최근 --keep개만 남기고 오래된 백업을 지운다.
- 표준 라이브러리만 써서, 백엔드 코드 없이 python만 있으면 돈다.
"""
import argparse
import os
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

NAMES = ("app.sqlite3", "metrics.sqlite3")  # 로그인 저장 창구, 사용 지표


def backup_one(source: Path, dest: Path, stamp: str) -> Path:
    target = dest / f"{source.stem}-{stamp}.sqlite3"
    partial = target.with_suffix(".partial")
    reader = sqlite3.connect(f"file:{source.as_posix()}?mode=ro", uri=True, timeout=30)
    writer = sqlite3.connect(partial)
    try:
        reader.backup(writer)
        result = writer.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        writer.close()
        reader.close()
    if result != "ok":
        partial.unlink(missing_ok=True)
        raise RuntimeError(f"{source.name} 백업본의 무결성 검사 실패: {result}")
    os.chmod(partial, 0o600)
    partial.replace(target)  # 다 쓴 뒤에만 이름을 붙여, 중간에 멈춘 백업이 정상 백업처럼 보이지 않게 한다
    return target


def prune(dest: Path, stem: str, keep: int) -> list[Path]:
    old = sorted(dest.glob(f"{stem}-*.sqlite3"))[:-keep]
    for path in old:
        path.unlink()
    return old


def run(source_dir: Path, dest: Path, keep: int, now: datetime | None = None) -> list[Path]:
    if keep < 1:
        raise ValueError("--keep은 1 이상이어야 합니다.")
    if not source_dir.is_dir():
        raise FileNotFoundError(f"DB 폴더가 없습니다: {source_dir}")
    dest.mkdir(parents=True, exist_ok=True)
    os.chmod(dest, 0o700)
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%d-%H%M%S")
    made = []
    for name in NAMES:
        source = source_dir / name
        if source.exists():
            made.append(backup_one(source, dest, stamp))
            prune(dest, source.stem, keep)
    if not made:
        raise FileNotFoundError(f"백업할 DB 파일이 없습니다: {source_dir}")
    return made


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="바이브온 SQLite DB 백업")
    parser.add_argument("--source", type=Path, required=True, help="DB 파일이 있는 폴더 (backend/data)")
    parser.add_argument("--dest", type=Path, required=True, help="백업을 둘 폴더")
    parser.add_argument("--keep", type=int, default=14, help="파일마다 남길 백업 수 (기본 14)")
    args = parser.parse_args(argv)
    try:
        for path in run(args.source, args.dest, args.keep):
            print(f"백업: {path}")
    except (OSError, RuntimeError, ValueError, sqlite3.Error) as error:
        print(f"백업 실패: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
