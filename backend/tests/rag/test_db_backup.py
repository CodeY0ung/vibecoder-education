"""DB 백업 스크립트(infra/db/backup.py)."""
import importlib.util
import os
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from core.store import SqliteStore, TokenBox

SCRIPT = Path(__file__).resolve().parents[3] / "infra" / "db" / "backup.py"
spec = importlib.util.spec_from_file_location("db_backup", SCRIPT)
backup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)

START = datetime(2026, 12, 15, 3, 0, tzinfo=UTC)


def make_data(folder: Path) -> SqliteStore:
    store = SqliteStore(str(folder / "app.sqlite3"), TokenBox(Fernet.generate_key().decode()))
    member = store.find_or_create_member("github", "123", "소연")
    store.save_session("s1", member.id, "github", 9e12)
    metrics = sqlite3.connect(folder / "metrics.sqlite3")
    metrics.execute("CREATE TABLE events (kind TEXT)")
    metrics.execute("INSERT INTO events VALUES ('ask')")
    metrics.commit()
    metrics.close()
    return store


def test_both_databases_are_backed_up_while_the_server_keeps_its_connection(tmp_path):
    data, dest = tmp_path / "data", tmp_path / "backups"
    data.mkdir()
    store = make_data(data)  # 서버처럼 연결을 연 채로 백업한다
    made = backup.run(data, dest, keep=14, now=START)
    assert sorted(path.name for path in made) == ["app-20261215-030000.sqlite3", "metrics-20261215-030000.sqlite3"]
    copy = sqlite3.connect(dest / "app-20261215-030000.sqlite3")
    assert copy.execute("SELECT id FROM members").fetchall() == [("github:123",)]
    assert sqlite3.connect(dest / "metrics-20261215-030000.sqlite3").execute("SELECT kind FROM events").fetchall() == [
        ("ask",)
    ]
    assert store.get_member("github:123") is not None  # 원본은 그대로
    assert not list(dest.glob("*.partial"))


def test_only_the_latest_backups_are_kept(tmp_path):
    data, dest = tmp_path / "data", tmp_path / "backups"
    data.mkdir()
    make_data(data)
    for day in range(4):
        backup.run(data, dest, keep=2, now=START + timedelta(days=day))
    assert sorted(path.name for path in dest.glob("app-*.sqlite3")) == [
        "app-20261217-030000.sqlite3", "app-20261218-030000.sqlite3"
    ]
    assert len(list(dest.glob("metrics-*.sqlite3"))) == 2


def test_missing_folder_or_files_fail_with_exit_code_1(tmp_path, capsys):
    assert backup.main(["--source", str(tmp_path / "없음"), "--dest", str(tmp_path / "b")]) == 1
    (tmp_path / "empty").mkdir()
    assert backup.main(["--source", str(tmp_path / "empty"), "--dest", str(tmp_path / "b")]) == 1
    assert "백업 실패" in capsys.readouterr().err
    with pytest.raises(ValueError):
        backup.run(tmp_path / "empty", tmp_path / "b", keep=0)


def test_command_line_backs_up(tmp_path, capsys):
    data = tmp_path / "data"
    data.mkdir()
    make_data(data)
    assert backup.main(["--source", str(data), "--dest", str(tmp_path / "b")]) == 0
    assert capsys.readouterr().out.count("백업:") == 2


@pytest.mark.skipif(os.name == "nt", reason="Windows는 파일 권한이 소유자·그룹·기타로 나뉘지 않는다")
def test_backups_are_owner_only(tmp_path):
    data, dest = tmp_path / "data", tmp_path / "backups"
    data.mkdir()
    make_data(data)
    made = backup.run(data, dest, keep=14, now=START)
    assert all(path.stat().st_mode & 0o777 == 0o600 for path in made)
    assert dest.stat().st_mode & 0o777 == 0o700
