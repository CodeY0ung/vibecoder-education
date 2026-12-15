"""로그인 저장 창구(core/store): 회원, 세션, GitHub 토큰."""
import os
import sqlite3

import pytest
from cryptography.fernet import Fernet

from core.store import SqliteStore, TokenBox, database_file

KEY = Fernet.generate_key().decode()
DAY = 86_400.0


class Clock:
    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def store(clock):
    return SqliteStore(":memory:", TokenBox(KEY), clock)


def login(store, clock, session_id="s1", repo_access=False):
    member = store.find_or_create_member("github", "123", "소연")
    store.save_session(session_id, member.id, "github", clock.now + DAY, repo_access)
    return member


def test_member_is_created_once(store):
    first = store.find_or_create_member("github", "123", "소연")
    again = store.find_or_create_member("github", "123", "다른 이름")
    assert first == again and first.id == "github:123"
    assert store.find_or_create_member("kakao", "123", "소연").id == "kakao:123"
    assert store.get_member("github:123") == first and store.get_member("github:999") is None


def test_session_is_read_until_it_expires(store, clock):
    member = login(store, clock, repo_access=True)
    session = store.read_session("s1")
    assert (session.member_id, session.provider, session.repo_access) == (member.id, "github", True)
    assert store.read_session("없는 번호") is None
    clock.now += DAY
    assert store.read_session("s1") is None


def test_session_number_is_stored_only_as_a_hash(tmp_path, clock):
    file = tmp_path / "app.sqlite3"
    login(SqliteStore(str(file), TokenBox(KEY), clock), clock, session_id="비밀-세션-번호")
    ids = [row[0] for row in sqlite3.connect(file).execute("SELECT id_hash FROM sessions")]
    assert len(ids) == 1 and "비밀-세션-번호" not in ids[0]


def test_logout_one_device_or_all(store, clock):
    member = login(store, clock, "a")
    store.save_session("b", member.id, "github", clock.now + DAY)
    store.delete_session("a")
    assert store.read_session("a") is None and store.read_session("b") is not None
    store.delete_member_sessions(member.id)
    assert store.read_session("b") is None


def test_expired_sessions_are_counted_and_removed(store, clock):
    member = login(store, clock, "old")
    store.save_session("new", member.id, "github", clock.now + 3 * DAY)
    assert store.delete_expired_sessions(clock.now + 2 * DAY) == 1
    assert store.delete_expired_sessions(clock.now + 2 * DAY) == 0
    assert store.read_session("new") is not None


def test_token_is_encrypted_at_rest_and_read_back(tmp_path, clock):
    file = tmp_path / "app.sqlite3"
    store = SqliteStore(str(file), TokenBox(KEY), clock)
    member = login(store, clock)
    store.save_github_token(member.id, "gho_secret", repo_access=True)
    raw = sqlite3.connect(file).execute("SELECT token FROM github_tokens").fetchone()[0]
    assert b"gho_secret" not in raw
    assert store.read_github_token(member.id) == "gho_secret" and store.github_repo_access(member.id)
    # 키가 다르면 읽지 못하고 None (오류로 서버가 멈추지 않는다)
    assert SqliteStore(str(file), TokenBox(Fernet.generate_key().decode()), clock).read_github_token(member.id) is None


def test_repo_token_is_not_overwritten_by_a_plain_login_token(store, clock):
    member = login(store, clock)
    store.save_github_token(member.id, "plain-1")
    store.save_github_token(member.id, "repo-1", repo_access=True)  # 권한 없는 토큰은 바꾼다
    store.save_github_token(member.id, "plain-2")  # 다시 로그인: repo 권한이 없는 새 토큰
    assert store.read_github_token(member.id) == "repo-1" and store.github_repo_access(member.id)
    store.save_github_token(member.id, "repo-2", repo_access=True)  # 권한 있는 새 토큰은 바꾼다
    assert store.read_github_token(member.id) == "repo-2"


def test_token_is_removed_when_no_live_session_is_left(store, clock):
    member = login(store, clock, "a")
    store.save_session("b", member.id, "github", clock.now + 2 * DAY)
    store.save_github_token(member.id, "repo", repo_access=True)
    store.delete_session("a")
    assert store.read_github_token(member.id) == "repo"  # 다른 기기의 세션이 남아 있다
    store.delete_session("b")
    assert store.read_github_token(member.id) is None and not store.github_repo_access(member.id)

    store.save_session("c", member.id, "github", clock.now + DAY)
    store.save_github_token(member.id, "repo", repo_access=True)
    store.delete_expired_sessions(clock.now + DAY)
    assert store.read_github_token(member.id) is None


def test_delete_member_removes_everything(store, clock):
    member = login(store, clock)
    store.save_github_token(member.id, "repo", repo_access=True)
    store.delete_member(member.id)
    assert store.get_member(member.id) is None
    assert store.read_session("s1") is None and store.read_github_token(member.id) is None


def test_data_survives_reopening_the_file(tmp_path, clock):
    file = str(tmp_path / "app.sqlite3")
    member = login(SqliteStore(file, TokenBox(KEY), clock), clock)
    reopened = SqliteStore(file, TokenBox(KEY), clock)
    assert reopened.get_member(member.id) == member and reopened.read_session("s1") is not None


@pytest.mark.skipif(os.name == "nt", reason="Windows는 파일 권한이 소유자·그룹·기타로 나뉘지 않는다")
def test_database_file_is_owner_only(tmp_path, clock):
    file = tmp_path / "app.sqlite3"
    SqliteStore(str(file), TokenBox(KEY), clock)
    assert file.stat().st_mode & 0o777 == 0o600


def test_database_url():
    assert database_file("").endswith("app.sqlite3")
    assert database_file("sqlite:///data/x.sqlite3") == "data/x.sqlite3"
    with pytest.raises(ValueError):
        database_file("postgresql://localhost/vibeon")


def test_session_needs_an_existing_member(store, clock):
    with pytest.raises(sqlite3.IntegrityError):
        store.save_session("s1", "github:없음", "github", clock.now + DAY)
