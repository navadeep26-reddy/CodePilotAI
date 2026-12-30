"""Optional GitHub OAuth for public repositories. Tokens remain server-side in memory."""
import os
import secrets
import time
import hmac
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse

from . import github

router = APIRouter(prefix="/api/auth")
STATE_COOKIE = "cp_oauth_state"
SESSION_COOKIE = "cp_session"
sessions: dict[str, tuple[float, str, dict]] = {}
states: dict[str, float] = {}


def configured() -> bool:
    return bool(os.getenv("GITHUB_CLIENT_ID") and os.getenv("GITHUB_CLIENT_SECRET"))


def secure() -> bool:
    return os.getenv("COOKIE_SECURE", "false").lower() == "true"


def cookie(response: Response, name: str, value: str, max_age: int):
    response.set_cookie(name, value, max_age=max_age, httponly=True, secure=secure(), samesite="lax", path="/")


def prune():
    now = time.time()
    for key, item in list(sessions.items()):
        if item[0] <= now:
            sessions.pop(key, None)
    for key, expiry in list(states.items()):
        if expiry <= now:
            states.pop(key, None)


def session(request: Request):
    prune()
    return sessions.get(request.cookies.get(SESSION_COOKIE, ""))


@router.get("/status")
def status(request: Request):
    current = session(request)
    return {"configured": configured(), "connected": bool(current), "user": current[2] if current else None}


@router.get("/github")
def start():
    if not configured():
        raise HTTPException(503, "GitHub OAuth is not configured. Public browsing is available.")
    prune()
    state = secrets.token_urlsafe(32)
    states[state] = time.time() + 600
    query = urlencode({
        "client_id": os.environ["GITHUB_CLIENT_ID"],
        "redirect_uri": os.getenv("GITHUB_REDIRECT_URI", "http://localhost:5173/api/auth/callback"),
        "state": state,
        # No scopes: access to public information only.
    })
    response = RedirectResponse("https://github.com/login/oauth/authorize?" + query)
    cookie(response, STATE_COOKIE, state, 600)
    return response


@router.get("/callback")
async def callback(request: Request, code: str = "", state: str = ""):
    prune()
    saved = request.cookies.get(STATE_COOKIE, "")
    if not configured() or not saved or not state or not hmac.compare_digest(saved, state) or state not in states:
        raise HTTPException(400, "Invalid or expired OAuth state")
    states.pop(state, None)
    if not code:
        raise HTTPException(400, "GitHub authorization was cancelled")
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post("https://github.com/login/oauth/access_token", data={
                "client_id": os.environ["GITHUB_CLIENT_ID"], "client_secret": os.environ["GITHUB_CLIENT_SECRET"],
                "code": code, "redirect_uri": os.getenv("GITHUB_REDIRECT_URI", "http://localhost:5173/api/auth/callback"),
            }, headers={"Accept": "application/json"})
            response.raise_for_status()
            token = response.json().get("access_token")
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(502, "GitHub authorization failed") from exc
    if not token:
        raise HTTPException(401, "GitHub authorization failed")
    profile = await github.get("/user", token=token)
    sid = secrets.token_urlsafe(32)
    sessions[sid] = (time.time() + 28800, token, {"login": profile["login"], "name": profile.get("name")})
    redirect = RedirectResponse(os.getenv("FRONTEND_URL", "http://localhost:5173"), status_code=303)
    redirect.delete_cookie(STATE_COOKIE, path="/")
    cookie(redirect, SESSION_COOKIE, sid, 28800)
    return redirect


@router.post("/logout")
def logout(request: Request, response: Response):
    sessions.pop(request.cookies.get(SESSION_COOKIE, ""), None)
    response.delete_cookie(SESSION_COOKIE, path="/", secure=secure(), httponly=True, samesite="lax")
    return {"connected": False}


@router.get("/repositories")
async def account_repositories(request: Request, page: int = 1):
    current = session(request)
    if not current:
        raise HTTPException(401, "Connect GitHub first")
    if not 1 <= page <= 100:
        raise HTTPException(422, "Invalid page")
    data = await github.get("/user/repos", {"visibility": "public", "affiliation": "owner,collaborator", "sort": "updated", "per_page": 30, "page": page}, current[1])
    return {"items": [github.repository(r) for r in data if not r.get("private")], "has_more": len(data) == 30}
