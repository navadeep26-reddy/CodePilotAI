# CodePilot AI

**Browse public GitHub repositories and review Python code with Ruff.**

[![CodePilot CI](https://github.com/navadeep26-reddy/CodePilotAI/actions/workflows/ci.yml/badge.svg)](https://github.com/navadeep26-reddy/CodePilotAI/actions/workflows/ci.yml)

## Skills demonstrated

[![TypeScript](https://img.shields.io/static/v1?label=&message=TypeScript&color=ddf4ff&style=flat)](https://github.com/topics/typescript) [![React](https://img.shields.io/static/v1?label=&message=React&color=ddf4ff&style=flat)](https://github.com/topics/react) [![FastAPI](https://img.shields.io/static/v1?label=&message=FastAPI&color=ddf4ff&style=flat)](https://github.com/topics/fastapi) [![Python](https://img.shields.io/static/v1?label=&message=Python&color=ddf4ff&style=flat)](https://github.com/topics/python) [![SQLite](https://img.shields.io/static/v1?label=&message=SQLite&color=ddf4ff&style=flat)](https://github.com/topics/sqlite) [![GitHub API](https://img.shields.io/static/v1?label=&message=GitHub%20API&color=ddf4ff&style=flat)](https://github.com/topics/github-api) [![Code review](https://img.shields.io/static/v1?label=&message=Code%20review&color=ddf4ff&style=flat)](https://github.com/topics/code-review) [![Ruff](https://img.shields.io/static/v1?label=&message=Ruff&color=ddf4ff&style=flat)](https://github.com/topics/ruff)

React, TypeScript, FastAPI, SQLite, GitHub OAuth, Ruff, pytest, Vitest and GitHub Actions.

## Try your first review

1. Follow [Setup and run](#setup-and-run), then open [the local dashboard](http://localhost:5173).
2. Import a public Python repository such as `navadeep26-reddy/College-Course-Registration-System`. Open `app.py` to inspect the source.
3. Run a static analysis with AI review turned off. Check which files were scanned, then open a finding to compare its line number with the source.
4. Download the JSON report to keep a copy outside the browser workspace.

Public browsing and Ruff analysis work without GitHub OAuth or a model key. [Optional model setup](#optional-model-setup) explains what changes when you enable AI review.

## Repository browser

- Responsive dark dashboard with actual workspace counts and language distribution.
- Import public GitHub repos using a URL or owner/repository. Search public GitHub, filter and sort imported repositories, switch grid/list views and remove or refresh imports.
- SQLite persistence for each browser's workspace.
- Branch and directory navigation, safe text previews (up to 256 KB), README preview and paginated commit history.
- Optional GitHub OAuth with server-side sessions, logout and public account repository listing.
- API validation, network timeouts, rate-limit errors, and loading, empty and error states.
- Pytest and Vitest tests; GitHub Actions tests and builds on every push and pull request.

## Python code review

- Run Ruff against public Python source from an immutable commit snapshot. No cloning, execution, imports, plugins, repository configuration or automatic code changes.
- Review file paths, line/column references, rule IDs, severity, recommendations, and links to the source commit.
- Bug detector filters high and medium severity findings. Scores are **heuristics for scanned files**, starting at 100 minus 8 per high, 3 per medium and 1 per low finding, floored at 0. No score is reported if no files are scanned.
- Limits: first 10 eligible Python files in alphabetical order, 64 KB/file, 256 KB total, UTF-8, first 500 displayed diagnostics. Ignored, oversized, unscanned and truncated-tree coverage is disclosed. No whole-repository or security guarantee.
- SQLite stores the last 20 reports per browser workspace. Review history and download JSON reports.
- Optional AI review is available through a server-configured OpenAI-compatible chat-completions endpoint, with opt-in for each scan. The model receives up to 16,000 characters of sampled public source and 40 static findings. Model feedback is advisory and does not alter scores. No AI credentials are needed for Ruff.

### Optional model setup

Set CODEPILOT_AI_URL (complete chat-completions endpoint), CODEPILOT_AI_MODEL, and CODEPILOT_AI_KEY if required by your chosen provider, in the backend process environment. A local compatible model endpoint can be used without a paid API. Restart the server and enable Include AI review inside Code Review. Leave the variables blank for static analysis only. Review provider privacy and cost before enabling the model; public source may contain sensitive data. The model may quote code in its saved response.

Private repositories, dedicated security scanning and code modification are outside the current scope. AI review is tested with mocked responses, and real inference requires model configuration.

## Technology

The dashboard includes a Technology stack section showing the skills used in the current release.

- **Frontend:** React 19 · TypeScript · Vite · CSS · Lucide
- **Backend:** Python · FastAPI · Uvicorn · HTTPX
- **Data & APIs:** SQLite · SQL · REST · GitHub API · OAuth
- **AI & analysis:** Optional LLM review · Prompt engineering · Ruff
- **Testing:** Pytest · Vitest · React Testing Library
- **DevOps & automation:** Git · GitHub Actions · Windows Batch · PowerShell


React 19 · TypeScript · Vite · Lucide · Python · FastAPI · SQLite · GitHub REST API · Pytest · Vitest · GitHub Actions.

## Setup and run

Requires Python 3.11+ and Node.js 22+. Run from the repository root.

### Windows quick start

Download or clone the latest repository and extract the entire folder. Double-click `Setup.cmd` to install dependencies into a local Python virtual environment and the frontend folder. Double-click `Start.cmd` to check prerequisites, install missing dependencies, start both local servers in separate windows and open the browser once ready. Keep both server windows open; close them to stop the application. Ports 8000 and 5173 must be available. No PowerShell execution-policy changes or virtual environment activation are required. The scripts use `npm.cmd` to avoid blocked `npm.ps1` scripts. Install missing Python or Node.js from their official sites and reopen the terminal before retrying.

### Manual setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

In a second terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open http://localhost:5173. The frontend proxies API requests to FastAPI at http://localhost:8000; API docs are at http://localhost:8000/docs. Public browsing requires no credentials.

On GitHub Codespaces, forward port 5173, keep port 8000 private, and run Vite with npm run dev -- --host 0.0.0.0. Configure FRONTEND_URL to the forwarded HTTPS origin and COOKIE_SECURE=true. Do not make a development server public with real secrets.

## Optional GitHub OAuth

1. In GitHub, open Settings → Developer settings → OAuth Apps → New OAuth App.
2. Use http://localhost:5173 as the homepage and http://localhost:5173/api/auth/callback as the callback URL.
3. Set GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET, GITHUB_REDIRECT_URI, and FRONTEND_URL in the backend process environment. See .env.example. For a hosted setup use the actual HTTPS frontend origin/callback and COOKIE_SECURE=true.
4. Restart the backend and connect from Settings.

The application requests no extra OAuth scopes and lists public repositories only. Tokens are kept in an expiring, in-process server session, so restart or logout disconnects the user. This single-process MVP is not designed for multi-worker production authentication. Never commit secrets. Public exploration is subject to GitHub's unauthenticated API limits. Workspace cookies are opaque and HttpOnly. Imported repository metadata is isolated by workspace ID. For production, configure HTTPS, request rate limiting and persistent session storage before opening the service to the public.

## Tests

```powershell
python -m pytest backend/tests -q
cd frontend
npm.cmd install
npm.cmd test
npm.cmd run build
```

GitHub and model API tests use mocked responses to avoid external credentials and rate limits. Ruff tests run the actual analyzer on fixture source.

## Layout

```text
backend/app/        API, storage, OAuth and GitHub REST client
backend/tests/      API and integration tests
frontend/src/       dashboard, repository browser, styles, tests
docs/               development roadmap
.github/workflows/  automated CI
```

## Development roadmap

See [the five-day plan](docs/ROADMAP.md). The app never executes imported code. Future edits require user approval.

Licensed under [MIT](LICENSE).
