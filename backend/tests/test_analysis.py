import base64
import asyncio

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app import analysis, github, storage
from backend.app.main import app

COMMIT = "a" * 40
TREE = "b" * 40
BLOB = "c" * 40
REPO = {"owner": "demo", "name": "example", "full_name": "demo/example", "default_branch": "main", "visibility": "public"}


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "DATABASE", str(tmp_path / "analysis.db"))
    monkeypatch.delenv("CODEPILOT_AI_URL", raising=False)
    monkeypatch.delenv("CODEPILOT_AI_MODEL", raising=False)
    return TestClient(app)


@pytest.fixture
def github_mock(monkeypatch):
    entries = [
        {"path": "app.py", "type": "blob", "mode": "100644", "sha": BLOB, "size": 24},
        {"path": "venv/skip.py", "type": "blob", "mode": "100644", "sha": BLOB, "size": 24},
        {"path": "symlink.py", "type": "blob", "mode": "120000", "sha": BLOB, "size": 10},
    ]
    calls = []
    async def details(owner, repo):
        return REPO
    async def get(path, params=None, token=None):
        calls.append((path, params))
        if "/commits/" in path:
            return {"sha": COMMIT, "commit": {"tree": {"sha": TREE}}}
        if "/git/trees/" in path:
            return {"tree": entries, "truncated": False}
        if "/git/blobs/" in path:
            return {"encoding": "base64", "content": base64.b64encode(b"import os\nprint(missing)\n").decode()}
        raise AssertionError(path)
    monkeypatch.setattr(github, "details", details)
    monkeypatch.setattr(github, "get", get)
    return entries, calls


def test_real_ruff_reports_undefined_name_and_unused_import():
    findings = analysis.run_ruff("import os\nprint(missing)\n", "app.py")
    assert {f["code"] for f in findings} >= {"F401", "F821"}
    bug = next(f for f in findings if f["code"] == "F821")
    assert bug["line"] == 2 and bug["severity"] == "high" and bug["path"] == "app.py"


def test_syntax_error_is_high_severity():
    findings = analysis.run_ruff("def broken(:\n", "broken.py")
    assert findings and any(f["severity"] == "high" for f in findings)


def test_score_is_bounded_and_no_file_is_not_scored():
    assert analysis.quality_score({"high": 1, "medium": 2, "low": 1}, 1) == 85
    assert analysis.quality_score({"high": 100, "medium": 0, "low": 0}, 1) == 0
    assert analysis.quality_score({"high": 0, "medium": 0, "low": 0}, 0) is None


def test_scan_and_persistence(client, github_mock):
    assert client.get("/api/analysis/status").json()["ai_configured"] is False
    assert client.post("/api/analysis/run", json={"repository": "demo/example", "ref": "main"}).status_code == 404
    assert client.post("/api/repositories/import", json={"repository": "demo/example"}).status_code == 200
    response = client.post("/api/analysis/run", json={"repository": "demo/example", "ref": "main"})
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["commit"] == COMMIT and report["files"][0]["path"] == "app.py"
    assert report["ignored_count"] == 2 and report["partial"]
    assert report["score"] == 91 and report["counts"]["high"] == 1
    assert report["ai"]["status"] == "not_requested"
    assert client.get("/api/analysis/reports").json()[0]["id"] == report["id"]
    assert TestClient(app).get("/api/analysis/reports").json() == []
    assert len([path for path, _ in github_mock[1] if "/git/blobs/" in path]) == 1


def test_file_cap_and_partial_coverage(client, github_mock, monkeypatch):
    entries, _ = github_mock
    entries.append({"path": "b.py", "type": "blob", "mode": "100644", "sha": BLOB, "size": 24})
    monkeypatch.setattr(analysis, "MAX_FILES", 1)
    client.post("/api/repositories/import", json={"repository": "demo/example"})
    r = client.post("/api/analysis/run", json={"repository": "demo/example", "ref": "main"})
    assert r.status_code == 200
    assert r.json()["unscanned_count"] == 1 and r.json()["partial"]


def test_no_python_files(client, github_mock):
    github_mock[0].clear()
    client.post("/api/repositories/import", json={"repository": "demo/example"})
    report = client.post("/api/analysis/run", json={"repository": "demo/example", "ref": "main", "use_ai": True}).json()
    assert report["score"] is None and report["files"] == [] and report["ai"]["status"] == "no_source"


def test_ai_opt_in_unconfigured_preserves_static_result(client, github_mock):
    client.post("/api/repositories/import", json={"repository": "demo/example"})
    report = client.post("/api/analysis/run", json={"repository": "demo/example", "ref": "main", "use_ai": True}).json()
    assert report["score"] == 91 and report["ai"]["status"] == "unconfigured"


def test_ai_review_provider_request(monkeypatch):
    monkeypatch.setenv("CODEPILOT_AI_URL", "https://model.example/v1/chat/completions")
    monkeypatch.setenv("CODEPILOT_AI_MODEL", "test-model")
    monkeypatch.setenv("CODEPILOT_AI_KEY", "mock-secret")
    original = httpx.AsyncClient
    def provider(request):
        assert request.url.host == "model.example"
        assert request.headers["Authorization"] == "Bearer mock-secret"
        assert b"source_excerpt_first_lines" in request.content
        return httpx.Response(200, json={"choices": [{"message": {"content": "Fix the undefined name."}}]})
    monkeypatch.setattr(analysis.httpx, "AsyncClient", lambda **kwargs: original(**kwargs, transport=httpx.MockTransport(provider)))
    result = asyncio.run(analysis.ai_review("demo/example", COMMIT, [{"path": "app.py", "source_excerpt_first_lines": "print(missing)"}], []))
    assert result == {"status": "completed", "text": "Fix the undefined name.", "model": "test-model"}


def test_provider_failure_does_not_invent_review(monkeypatch):
    monkeypatch.setenv("CODEPILOT_AI_URL", "https://model.example/v1/chat/completions")
    monkeypatch.setenv("CODEPILOT_AI_MODEL", "test-model")
    original = httpx.AsyncClient
    monkeypatch.setattr(analysis.httpx, "AsyncClient", lambda **kwargs: original(**kwargs, transport=httpx.MockTransport(lambda request: httpx.Response(503))))
    result = asyncio.run(analysis.ai_review("demo/example", COMMIT, [], []))
    assert result["status"] == "failed" and result["text"] is None
