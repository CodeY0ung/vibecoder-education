"""GitHub 로그인과 비공개 저장소 분석. 네트워크 없이 돈다."""
import asyncio
import json
import time
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient

from apps.accounts.adapter.inbound.api import STATE_COOKIE
from apps.accounts.adapter.outbound.github_oauth import GitHubOAuth
from apps.accounts.adapter.outbound.google_oauth import GoogleOAuth
from apps.accounts.adapter.outbound.kakao_oauth import KakaoOAuth
from apps.accounts.app.login_service import LoginService
from apps.accounts.app.ports.output import IdentityProvider
from apps.accounts.dependencies import get_login_service
from apps.accounts.domain.account import LoginFailed, NotConfigured, Profile
from apps.analysis.adapter.outbound.github_source import GitHubSource
from apps.analysis.dependencies import get_job_service
from apps.analysis.domain.errors import LoginRequired
from apps.analysis.domain.job import Repository
from apps.analysis.domain.limits import Limits
from core import auth
from main import app
from tests.input.test_analyses import FakeSource, make_service

TOKEN = "gho_user_token_value"


class FakeProvider(IdentityProvider):
    def __init__(self, user="1", configured=True):
        self.user, self.configured, self.codes, self.asked_repo = user, configured, [], []

    def authorize_url(self, state, repo=False):
        if not self.configured:
            raise NotConfigured("설정 없음")
        self.asked_repo.append(repo)
        return f"https://github.com/login/oauth/authorize?state={state}"

    async def profile(self, code):
        self.codes.append(code)
        if code == "bad":
            raise LoginFailed("실패")
        # 비공개 저장소 연결을 요청한 로그인에서만 GitHub가 repo 권한을 준다고 가정한다
        return Profile("github", self.user, "영", TOKEN, repo_access=bool(self.asked_repo and self.asked_repo[-1]))


@pytest.fixture
def site(tmp_path):
    provider = FakeProvider()
    service, _ = make_service(tmp_path, source=PrivateSource())
    app.dependency_overrides[get_login_service] = lambda: LoginService(provider)
    app.dependency_overrides[get_job_service] = lambda: service
    try:
        yield provider, service
    finally:
        app.dependency_overrides.clear()


def log_in(client, code="good", repo=False):
    started = client.get("/api/auth/github/login" + ("?repo=1" if repo else ""), follow_redirects=False)
    state = parse_qs(urlparse(started.headers["location"]).query)["state"][0]
    return client.get(f"/api/auth/github/callback?code={code}&state={state}", follow_redirects=False)


def test_login_sets_a_session_and_me_never_shows_the_token(site):
    with TestClient(app) as client:
        assert client.get("/api/me").status_code == 401
        started = client.get("/api/auth/github/login", follow_redirects=False)
        assert started.status_code == 303 and STATE_COOKIE in started.cookies
        assert "httponly" in started.headers["set-cookie"].lower()

        done = log_in(client)
        assert done.headers["location"] == "http://localhost:3000/"
        assert auth.SESSION_COOKIE in done.cookies and TOKEN not in done.headers["set-cookie"]
        me = client.get("/api/me")
        assert me.json() == {"id": "github:1", "name": "영", "provider": "github", "githubRepoAccess": False,
                                 "admin": False}
        assert TOKEN not in me.text and TOKEN not in repr(auth.read_session(client.cookies[auth.SESSION_COOKIE]))

        session_id = client.cookies[auth.SESSION_COOKIE]
        assert auth.store().read_github_token("github:1") == TOKEN  # DB에는 암호화해 두고 꺼낼 때 푼다
        assert client.post("/api/auth/logout").status_code == 204
        assert client.get("/api/me").status_code == 401 and auth.read_session(session_id) is None
        assert auth.store().read_github_token("github:1") is None  # 살아 있는 세션이 없으면 토큰도 지운다


def test_private_repository_access_is_asked_only_when_connecting(site):
    provider, _ = site
    with TestClient(app) as client:
        log_in(client)
        assert provider.asked_repo == [False] and client.get("/api/me").json()["githubRepoAccess"] is False
        # 비공개 저장소 연결: 로그인한 상태에서 repo=1로 다시 로그인하면 권한이 생긴다
        first = client.cookies[auth.SESSION_COOKIE]
        log_in(client, repo=True)
        assert provider.asked_repo == [False, True] and client.get("/api/me").json()["githubRepoAccess"] is True
        assert auth.read_session(first) is None  # 다시 로그인하면 이전 세션은 닫는다


@pytest.mark.parametrize("query", ["code=good&state=wrong", "state=x", "code=bad&state={state}"])
def test_failed_login_goes_back_with_an_error_mark(site, query):
    with TestClient(app) as client:
        started = client.get("/api/auth/github/login", follow_redirects=False)
        state = parse_qs(urlparse(started.headers["location"]).query)["state"][0]
        done = client.get(f"/api/auth/github/callback?{query.format(state=state)}", follow_redirects=False)
        assert done.headers["location"] == "http://localhost:3000/?loginError=1"
        assert client.get("/api/me").status_code == 401


def test_unknown_provider_and_missing_settings(site):
    provider, _ = site
    with TestClient(app) as client:
        assert client.get("/api/auth/naver/login", follow_redirects=False).status_code == 404
        provider.configured = False
        failed = client.get("/api/auth/github/login", follow_redirects=False)
        assert failed.headers["location"].endswith("?loginError=1")


def test_leaving_removes_every_session_of_the_user(site):
    with TestClient(app) as first, TestClient(app) as second:
        log_in(first)
        log_in(second)
        assert first.delete("/api/me").status_code == 204
        assert second.get("/api/me").status_code == 401
        assert first.delete("/api/me").status_code == 401


def test_expired_session_is_logged_out(site):
    session_id = auth.open_session("github:1", "영", "github", TOKEN)
    auth.store().save_session(session_id, "github:1", "github", time.time() - 1)
    assert auth.read_session(session_id) is None


# GitHub와 주고받기


def test_github_oauth_exchanges_the_code_and_reads_the_user():
    seen = []

    granted = {"access_token": TOKEN, "scope": "read:user"}

    def handler(request):
        seen.append(request)
        if request.url.host == "github.com":
            return httpx.Response(200, json=granted)
        return httpx.Response(200, json={"id": 7, "login": "young", "name": None})

    oauth = GitHubOAuth("id", "secret", "http://localhost:8000/api/auth/github/callback", httpx.MockTransport(handler))
    query = parse_qs(urlparse(oauth.authorize_url("s1")).query)
    assert query["state"] == ["s1"] and query["scope"] == ["read:user"]
    assert parse_qs(urlparse(oauth.authorize_url("s1", repo=True)).query)["scope"] == ["read:user repo"]
    profile = asyncio.run(oauth.profile("c1"))
    assert (profile.user_id, profile.name, profile.token, profile.repo_access) == ("github:7", "young", TOKEN, False)
    # 권한은 요청한 것이 아니라 GitHub가 실제로 준 scope로 판단한다
    granted["scope"] = "repo,read:user"
    assert asyncio.run(oauth.profile("c2")).repo_access is True
    assert TOKEN not in repr(profile)
    assert b"code=c1" in seen[0].content and seen[1].headers["authorization"] == f"Bearer {TOKEN}"

    with pytest.raises(NotConfigured):
        GitHubOAuth("", "", "x").authorize_url("s")
    refused = GitHubOAuth("id", "secret", "x", httpx.MockTransport(lambda r: httpx.Response(200, json={"error": "bad"})))
    with pytest.raises(LoginFailed):
        asyncio.run(refused.profile("c"))


def test_google_oauth_reads_the_user_and_keeps_no_token():
    seen = []

    def handler(request):
        seen.append(request)
        if request.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "ya29.google"})
        return httpx.Response(200, json={"sub": "1098", "name": "구글 영"})

    oauth = GoogleOAuth("id", "secret", "http://localhost:8000/api/auth/google/callback", httpx.MockTransport(handler))
    query = parse_qs(urlparse(oauth.authorize_url("s1", repo=True)).query)
    assert query["state"] == ["s1"] and query["scope"] == ["openid profile"] and query["response_type"] == ["code"]
    profile = asyncio.run(oauth.profile("c1"))
    # Google 토큰을 GitHub 토큰 자리에 넣으면 GitHub API를 Google 토큰으로 부르게 된다
    assert (profile.user_id, profile.name, profile.token, profile.repo_access) == ("google:1098", "구글 영", None, False)
    assert b"grant_type=authorization_code" in seen[0].content and seen[1].headers["authorization"] == "Bearer ya29.google"

    with pytest.raises(NotConfigured):
        GoogleOAuth("", "", "x").authorize_url("s")
    refused = GoogleOAuth("id", "secret", "x", httpx.MockTransport(lambda r: httpx.Response(400, json={})))
    with pytest.raises(LoginFailed):
        asyncio.run(refused.profile("c"))


def test_kakao_oauth_reads_the_nickname_and_keeps_no_token():
    seen = []

    def handler(request):
        seen.append(request)
        if request.url.host == "kauth.kakao.com":
            return httpx.Response(200, json={"access_token": "kakao-token"})
        return httpx.Response(200, json={"id": 4242, "kakao_account": {"profile": {"nickname": "카카오 영"}}})

    oauth = KakaoOAuth("rest-key", "secret", "http://localhost:8000/api/auth/kakao/callback", httpx.MockTransport(handler))
    query = parse_qs(urlparse(oauth.authorize_url("s1")).query)
    assert query["client_id"] == ["rest-key"] and query["state"] == ["s1"] and query["scope"] == ["profile_nickname"]
    profile = asyncio.run(oauth.profile("c1"))
    assert (profile.user_id, profile.name, profile.token, profile.repo_access) == ("kakao:4242", "카카오 영", None, False)
    assert b"client_secret=secret" in seen[0].content and seen[1].headers["authorization"] == "Bearer kakao-token"

    # 클라이언트 시크릿을 끈 앱은 시크릿 없이 보낸다
    no_secret = KakaoOAuth("rest-key", "", "x", httpx.MockTransport(handler))
    asyncio.run(no_secret.profile("c2"))
    assert b"client_secret" not in seen[2].content
    with pytest.raises(NotConfigured):
        KakaoOAuth("", "", "x").authorize_url("s")


def test_google_login_is_refused_when_not_set_up():
    service = LoginService(FakeProvider())
    with pytest.raises(NotConfigured):
        service.start("google")


def test_private_repository_is_read_only_with_the_users_token():
    seen = []

    def handler(request):
        seen.append(request.headers.get("authorization"))
        return httpx.Response(200, json={"private": True, "size": 1})

    source = GitHubSource(Limits(), token="server-token", transport=httpx.MockTransport(handler))
    assert asyncio.run(source.check(Repository("o", "r"), True, TOKEN)) is True
    assert seen == [f"Bearer {TOKEN}"]
    # 서버 토큰으로 보이는 비공개 저장소는 없는 것으로 다룬다
    with pytest.raises(LoginRequired):
        asyncio.run(source.check(Repository("o", "r"), False))


# 비공개 저장소의 작업은 본인에게만


class PrivateSource(FakeSource):
    """토큰이 있으면 비공개 저장소로 답한다."""

    def __init__(self):
        super().__init__()
        self.tokens = []

    async def check(self, repository, logged_in, token=None):
        return token is not None

    async def download(self, repository, destination, token=None):
        self.tokens.append(token)
        await super().download(repository, destination, token)


def test_private_job_is_shown_only_to_its_owner(site):
    provider, service = site
    with TestClient(app) as owner, TestClient(app) as other, TestClient(app) as anonymous:
        log_in(owner)
        provider.user = "2"
        log_in(other)

        created = owner.post("/api/analyses", json={"sourceUrl": "https://github.com/owner/repo"})
        assert created.status_code == 202 and TOKEN not in created.text
        job_id = created.json()["id"]
        for _ in range(200):
            if owner.get(f"/api/analyses/{job_id}").json()["status"] in ("done", "failed"):
                break
            time.sleep(0.01)

        assert owner.get(f"/api/analyses/{job_id}").status_code == 200
        assert other.get(f"/api/analyses/{job_id}").status_code == 404
        assert anonymous.get(f"/api/analyses/{job_id}").status_code == 401
        assert other.delete(f"/api/analyses/{job_id}").status_code == 404
        assert anonymous.delete(f"/api/analyses/{job_id}").status_code == 401
        # 사용자의 토큰으로 내려받고, 그 뒤에는 들고 있지 않는다
        assert service._source.tokens == [TOKEN] and service.get(job_id, "github:1").token is None
        assert TOKEN not in json.dumps(owner.get(f"/api/analyses/{job_id}").json())
        assert owner.delete(f"/api/analyses/{job_id}").status_code == 204


def test_public_job_stays_open_to_anyone_with_the_id(site):
    _, service = site
    service._source = FakeSource()  # 로그인한 사람이 공개 저장소를 분석한 경우
    with TestClient(app) as anonymous, TestClient(app) as member:
        log_in(member)
        job_id = member.post("/api/analyses", json={"sourceUrl": "https://github.com/owner/repo"}).json()["id"]
        assert member.get(f"/api/analyses/{job_id}").status_code == 200
        assert anonymous.get(f"/api/analyses/{job_id}").status_code == 200


def test_github_app_reads_only_installed_repositories():
    installs = {"total_count": 0}

    def handler(request):
        if request.url.host == "github.com":
            # OAuth App의 키로는 App이 준 code를 바꿀 수 없다
            ok = b"client_id=app-id" in request.content
            return httpx.Response(200, json={"access_token": TOKEN} if ok else {"error": "bad_verification_code"})
        if request.url.path == "/user/installations":
            return httpx.Response(200, json=installs)
        return httpx.Response(200, json={"id": 7, "login": "young"})

    oauth = GitHubOAuth("id", "secret", "cb", httpx.MockTransport(handler), app=("vibeon-read", "app-id", "app-secret"))
    query = parse_qs(urlparse(oauth.authorize_url("s1", repo=True)).query)
    assert query["client_id"] == ["app-id"] and query["state"] == ["s1"]
    # 아직 설치하지 않았으면 저장소를 고르는 화면으로 보낸다
    first = asyncio.run(oauth.profile("c1"))
    assert first.repo_access is False and first.install_url == "https://github.com/apps/vibeon-read/installations/new"
    installs["total_count"] = 1
    second = asyncio.run(oauth.profile("c2"))
    assert second.repo_access is True and second.install_url is None
