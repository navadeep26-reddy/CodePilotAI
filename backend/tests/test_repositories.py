import base64
import pytest
import httpx
from fastapi.testclient import TestClient

from backend.app import auth, github, storage
from backend.app.main import app

REPO = {"owner": {"login": "octocat"}, "name": "Hello-World", "full_name": "octocat/Hello-World",
        "description": "Example", "language": "Python", "stargazers_count": 42, "forks_count": 3,
        "default_branch": "main", "private": False, "updated_at": "2026-01-01T00:00:00Z"}


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "DATABASE", str(tmp_path / "workspace.db"))
    monkeypatch.delenv("GITHUB_CLIENT_ID", raising=False)
    monkeypatch.delenv("GITHUB_CLIENT_SECRET", raising=False)
    auth.sessions.clear()
    auth.states.clear()
    return TestClient(app)


@pytest.fixture
def mocked_github(monkeypatch):
    calls = []

    async def fake_get(path, params=None, token=None):
        calls.append((path, params, token))
        if path == "/search/repositories":
            return {"items": [REPO, {**REPO, "private": True}], "total_count": 50}
        if path.endswith("/branches"):
            return [{"name": "main"}, {"name": "feature/test"}]
        if path.endswith("/commits"):
            return [{"sha": "abc123456", "commit": {"message": "Initial", "author": {"name": "Author", "date": "2026-01-01T00:00:00Z"}}}]
        if path.endswith("/contents"):
            return [{"name": "src", "path": "src", "type": "dir"}, {"name": "README.md", "path": "README.md", "type": "file", "size": 10}]
        if path.endswith("/contents/src"):
            return [{"name": "main.py", "path": "src/main.py", "type": "file", "size": 10}]
        if path.endswith("/readme") or path.endswith("/contents/src/main.py"):
            return {"type": "file", "name": "main.py", "path": "src/main.py", "encoding": "base64", "size": 10,
                    "content": base64.b64encode(b"print('hi')").decode()}
        return REPO

    monkeypatch.setattr(github, "get", fake_get)
    return calls


def test_import_persistence_and_workspaces(client, mocked_github):
    assert client.get("/api/repositories").json() == []
    r = client.post("/api/repositories/import", json={"repository": "https://github.com/octocat/Hello-World"})
    assert r.status_code == 200 and r.json()["stars"] == 42
    assert client.post("/api/repositories/import", json={"repository": "octocat/Hello-World"}).status_code == 200
    assert len(client.get("/api/repositories").json()) == 1
    assert TestClient(app).get("/api/repositories").json() == []
    assert client.delete("/api/repositories/octocat/Hello-World").status_code == 200
    assert client.get("/api/repositories").json() == []


@pytest.mark.parametrize("bad", ["https://evil.example/octocat/Hello-World", "https://github.com/octocat/Hello-World/issues",
                                 "octocat/..", "octocat/repo?x=1", "https://[broken", "http://github.com/test/repo"])
def test_invalid_imports(client, mocked_github, bad):
    assert client.post("/api/repositories/import", json={"repository": bad}).status_code == 422
    assert not mocked_github


def test_explorer_routes(client, mocked_github):
    base = "/api/repositories/octocat/Hello-World"
    assert client.get(base).json()["visibility"] == "public"
    assert client.get(base + "/branches").json()["items"] == ["main", "feature/test"]
    assert client.get(base + "/tree", params={"ref": "main"}).json()[0]["name"] == "src"
    assert client.get(base + "/tree", params={"ref": "feature/test", "path": "src"}).json()[0]["name"] == "main.py"
    assert client.get(base + "/file", params={"ref": "main", "path": "src/main.py"}).json()["text"] == "print('hi')"
    assert client.get(base + "/readme", params={"ref": "main"}).json()["text"] == "print('hi')"
    assert client.get(base + "/commits", params={"ref": "main"}).json()["items"][0]["message"] == "Initial"
    assert client.get(base + "/file", params={"ref": "main", "path": "../secret"}).status_code == 422


def test_search_only_public(client, mocked_github):
    r = client.get("/api/search", params={"q": "python", "page": 2})
    assert r.status_code == 200 and r.json()["has_more"]
    assert len(r.json()["items"]) == 1
    assert mocked_github[0][1]["q"] == "python is:public"


def test_binary_and_large_preview():
    binary = {"type": "file", "size": 5, "encoding": "base64", "content": base64.b64encode(b"\0a").decode()}
    assert github.file_content(binary)["reason"] == "Binary file"
    assert github.file_content({**binary, "size": 300_000})["text"] is None


def test_auth_disabled_and_invalid_state(client):
    assert client.get("/api/auth/status").json() == {"configured": False, "connected": False, "user": None}
    assert client.get("/api/auth/github").status_code == 503
    assert client.get("/api/auth/callback", params={"state": "bad", "code": "bad"}).status_code == 400
    assert client.get("/api/auth/repositories").status_code == 401
    assert client.post("/api/auth/logout").json() == {"connected": False}


def test_oauth_state_cookie(client, monkeypatch):
    monkeypatch.setenv("GITHUB_CLIENT_ID", "example")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "example")
    r = client.get("/api/auth/github", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"].startswith("https://github.com/login/oauth/authorize?")
    assert "state=" in r.headers["location"]
    assert "HttpOnly" in r.headers["set-cookie"]
    assert client.get("/api/auth/callback", params={"state": "wrong", "code": "bad"}).status_code == 400


def test_reject_cross_origin_writes(client):
    assert client.post("/api/auth/logout", headers={"Origin": "https://evil.example"}).status_code == 403


@pytest.mark.parametrize("status,headers,expected", [(404, {}, 404), (403, {"x-ratelimit-remaining": "0"}, 429), (500, {}, 502)])
def test_github_error_mapping(client, monkeypatch, status, headers, expected):
    original = httpx.AsyncClient

    def make_client(**kwargs):
        return original(**kwargs, transport=httpx.MockTransport(lambda request: httpx.Response(status, headers=headers, json={})))

    monkeypatch.setattr(github.httpx, "AsyncClient", make_client)
    assert client.get("/api/repositories/octocat/Hello-World").status_code == expected


def test_oauth_callback_and_logout(client, monkeypatch):
    monkeypatch.setenv("GITHUB_CLIENT_ID", "example")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "example")
    original = httpx.AsyncClient

    def make_client(**kwargs):
        return original(**kwargs, transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"access_token": "test-secret"})))

    async def get(path, params=None, token=None):
        assert token == "test-secret"
        if path == "/user":
            return {"login": "octocat", "name": "Example"}
        return [REPO, {**REPO, "private": True}]

    monkeypatch.setattr(auth.httpx, "AsyncClient", make_client)
    monkeypatch.setattr(github, "get", get)
    client.get("/api/auth/github", follow_redirects=False)
    state = client.cookies[auth.STATE_COOKIE]
    response = client.get("/api/auth/callback", params={"code": "test-code", "state": state}, follow_redirects=False)
    assert response.status_code == 303
    assert client.get("/api/auth/status").json()["user"]["login"] == "octocat"
    assert "test-secret" not in str(client.cookies)
    assert len(client.get("/api/auth/repositories").json()["items"]) == 1
    assert client.post("/api/auth/logout").status_code == 200
    assert not client.get("/api/auth/status").json()["connected"]
    assert client.get("/api/auth/callback", params={"code": "test-code", "state": state}).status_code == 400
