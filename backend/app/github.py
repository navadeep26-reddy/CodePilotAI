"""Read-only GitHub REST client. Repository content is always treated as data."""
import base64
import binascii
import re
from urllib.parse import quote, urlsplit

import httpx
from fastapi import HTTPException

API = "https://api.github.com"
OWNER = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
REPO = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
MAX_FILE = 256_000


def slug(owner: str, repo: str) -> str:
    if not OWNER.fullmatch(owner) or not REPO.fullmatch(repo) or repo in {".", ".."}:
        raise HTTPException(422, "Invalid GitHub repository name")
    return f"{owner}/{repo}"


def parse_repository(value: str) -> tuple[str, str]:
    value = value.strip()
    if "://" in value:
        try:
            parsed = urlsplit(value)
        except ValueError as exc:
            raise HTTPException(422, "Invalid GitHub URL") from exc
        if parsed.scheme != "https" or parsed.netloc.lower() != "github.com" or parsed.query or parsed.fragment:
            raise HTTPException(422, "Enter an HTTPS GitHub repository URL or owner/repo")
        value = parsed.path.strip("/")
        if value.endswith(".git"):
            value = value[:-4]
    parts = value.split("/")
    if len(parts) != 2:
        raise HTTPException(422, "Enter owner/repo")
    slug(*parts)
    return parts[0], parts[1]


def safe_path(path: str) -> str:
    if not path:
        return ""
    if len(path) > 1024 or "\\" in path or any(ord(c) < 32 for c in path):
        raise HTTPException(422, "Invalid repository path")
    parts = path.split("/")
    if any(p in {"", ".", ".."} for p in parts):
        raise HTTPException(422, "Invalid repository path")
    return "/".join(quote(p, safe="") for p in parts)


def safe_ref(ref: str) -> str:
    if not ref or len(ref) > 250 or any(ord(c) < 32 for c in ref):
        raise HTTPException(422, "Invalid branch or ref")
    return ref


async def get(path: str, params: dict | None = None, token: str | None = None):
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=False, headers=headers) as client:
            response = await client.get(API + path, params=params)
    except httpx.RequestError as exc:
        raise HTTPException(502, "GitHub could not be reached. Try again.") from exc
    if response.status_code in {403, 429} and (
        response.headers.get("x-ratelimit-remaining") == "0"
        or response.status_code == 429
        or "rate limit" in response.text.lower()
    ):
        raise HTTPException(429, "GitHub API rate limit reached. Please try again later.")
    if response.status_code == 404:
        raise HTTPException(404, "Public repository or file not found")
    if response.status_code == 401:
        raise HTTPException(401, "GitHub authentication expired")
    if response.status_code >= 400:
        raise HTTPException(502, "GitHub returned an error")
    if response.is_redirect:
        raise HTTPException(404, "Repository moved. Enter its current GitHub URL.")
    try:
        return response.json()
    except ValueError as exc:
        raise HTTPException(502, "GitHub returned invalid data") from exc


def repository(data: dict) -> dict:
    owner = data["owner"]["login"]
    name = data["name"]
    return {
        "owner": owner, "name": name, "full_name": data["full_name"],
        "description": data.get("description"), "language": data.get("language"),
        "stars": data.get("stargazers_count", 0), "forks": data.get("forks_count", 0),
        "updated_at": data.get("updated_at"), "default_branch": data.get("default_branch", "main"),
        "visibility": "private" if data.get("private") else "public",
        "url": f"https://github.com/{slug(owner, name)}",
    }


async def details(owner: str, repo: str) -> dict:
    data = await get("/repos/" + slug(owner, repo))
    if data.get("private"):
        raise HTTPException(404, "Public repository not found")
    return repository(data)


def file_content(data: dict) -> dict:
    if not isinstance(data, dict) or data.get("type") != "file":
        raise HTTPException(422, "Select a regular file")
    size = data.get("size", 0)
    result = {"path": data.get("path", ""), "name": data.get("name", ""), "size": size, "text": None, "reason": None}
    if size > MAX_FILE or data.get("encoding") != "base64":
        result["reason"] = "File is too large or cannot be previewed"
        return result
    try:
        content = base64.b64decode(data.get("content", ""))
        if len(content) > MAX_FILE:
            result["reason"] = "File exceeds preview limit"
        elif b"\0" in content:
            result["reason"] = "Binary file"
        else:
            result["text"] = content.decode("utf-8")
    except (UnicodeDecodeError, binascii.Error, ValueError):
        result["reason"] = "Binary or unsupported file encoding"
    return result
