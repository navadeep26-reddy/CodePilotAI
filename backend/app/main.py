import asyncio
import os
import re
import secrets

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import analysis, auth, github, storage

app = FastAPI(title="CodePilot AI", version="0.3.0")
app.include_router(auth.router)


@app.middleware("http")
async def protect_writes(request: Request, call_next):
    # Same-origin access through the Vite proxy or a production reverse proxy.
    if request.method in {"POST", "DELETE"}:
        origin = request.headers.get("origin")
        allowed = {os.getenv("FRONTEND_URL", "http://localhost:5173"), "http://127.0.0.1:5173"}
        if origin and origin not in allowed:
            return JSONResponse({"detail": "Origin not allowed"}, status_code=403)
    return await call_next(request)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "codepilot-ai"}


def workspace(request: Request, response: Response):
    sid = request.cookies.get("cp_workspace", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", sid):
        sid = secrets.token_urlsafe(32)
        auth.cookie(response, "cp_workspace", sid, 60 * 60 * 24 * 365)
    return sid


class RepositoryInput(BaseModel):
    repository: str = Field(min_length=3, max_length=320)


@app.get("/api/repositories")
def saved(request: Request, response: Response):
    return storage.list_repositories(workspace(request, response))


@app.post("/api/repositories/import")
async def import_repo(body: RepositoryInput, request: Request, response: Response):
    owner, repo = github.parse_repository(body.repository)
    data = await github.details(owner, repo)
    storage.save_repository(workspace(request, response), data)
    return data


@app.delete("/api/repositories/{owner}/{repo}")
def remove_repo(owner: str, repo: str, request: Request, response: Response):
    storage.remove_repository(workspace(request, response), github.slug(owner, repo))
    return {"removed": True}


@app.get("/api/search")
async def search(q: str = Query(min_length=1, max_length=100), page: int = Query(1, ge=1, le=50)):
    # Force public search even if a query includes a visibility qualifier.
    public_query = q + " is:public"
    data = await github.get("/search/repositories", {"q": public_query, "per_page": 20, "page": page, "sort": "stars"})
    return {"items": [github.repository(r) for r in data.get("items", []) if not r.get("private")],
            "has_more": page * 20 < min(data.get("total_count", 0), 1000)}


@app.get("/api/repositories/{owner}/{repo}")
async def details(owner: str, repo: str):
    return await github.details(owner, repo)


@app.get("/api/repositories/{owner}/{repo}/branches")
async def branches(owner: str, repo: str, page: int = Query(1, ge=1, le=100)):
    data = await github.get("/repos/" + github.slug(owner, repo) + "/branches", {"per_page": 100, "page": page})
    return {"items": [b["name"] for b in data], "has_more": len(data) == 100}


@app.get("/api/repositories/{owner}/{repo}/commits")
async def commits(owner: str, repo: str, ref: str, page: int = Query(1, ge=1, le=100)):
    data = await github.get("/repos/" + github.slug(owner, repo) + "/commits",
                            {"sha": github.safe_ref(ref), "per_page": 20, "page": page})
    return {"items": [{
        "sha": c["sha"], "message": c["commit"]["message"], "author": c["commit"]["author"]["name"],
        "date": c["commit"]["author"]["date"],
    } for c in data], "has_more": len(data) == 20}


@app.get("/api/repositories/{owner}/{repo}/tree")
async def tree(owner: str, repo: str, ref: str, path: str = ""):
    suffix = github.safe_path(path)
    data = await github.get("/repos/" + github.slug(owner, repo) + "/contents" + ("/" + suffix if suffix else ""),
                            {"ref": github.safe_ref(ref)})
    if not isinstance(data, list):
        raise HTTPException(422, "Select a directory")
    return [{"name": d["name"], "path": d["path"], "type": d["type"], "size": d.get("size", 0)} for d in data]


@app.get("/api/repositories/{owner}/{repo}/file")
async def file(owner: str, repo: str, ref: str, path: str = Query(min_length=1)):
    data = await github.get("/repos/" + github.slug(owner, repo) + "/contents/" + github.safe_path(path),
                            {"ref": github.safe_ref(ref)})
    return github.file_content(data)


@app.get("/api/repositories/{owner}/{repo}/readme")
async def readme(owner: str, repo: str, ref: str):
    data = await github.get("/repos/" + github.slug(owner, repo) + "/readme", {"ref": github.safe_ref(ref)})
    return github.file_content(data)



class AnalysisInput(BaseModel):
    repository: str = Field(min_length=3, max_length=320)
    ref: str = Field(min_length=1, max_length=250)
    use_ai: bool = False


@app.get("/api/analysis/status")
def analysis_status():
    return {"ai_configured": analysis.ai_configured(), "max_files": analysis.MAX_FILES}


@app.get("/api/analysis/reports")
def reports(request: Request, response: Response):
    return storage.list_reports(workspace(request, response))


@app.post("/api/analysis/run")
async def analyze(body: AnalysisInput, request: Request, response: Response):
    owner, repo = github.parse_repository(body.repository)
    github.safe_ref(body.ref)
    sid = workspace(request, response)
    # Only imported repositories in this browser's workspace can be analyzed.
    if not any(r["full_name"].lower() == f"{owner}/{repo}".lower() for r in storage.list_repositories(sid)):
        raise HTTPException(404, "Import the repository into your workspace first")
    try:
        async with asyncio.timeout(120):
            report = await analysis.scan(owner, repo, body.ref, body.use_ai)
    except TimeoutError as exc:
        raise HTTPException(504, "Analysis timed out. Try again later.") from exc
    storage.save_report(sid, report)
    return report
