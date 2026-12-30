# CodePilot AI

**Your AI-powered software engineering companion.**

[![CodePilot CI](https://github.com/navadeep26-reddy/CodePilotAI/actions/workflows/ci.yml/badge.svg)](https://github.com/navadeep26-reddy/CodePilotAI/actions/workflows/ci.yml)

CodePilot AI helps developers explore GitHub repositories, understand source code, and improve software quality. The Day 1 workspace supports real public repository imports, browsing and account connection when OAuth is configured. AI analysis is scheduled for Days 2–5.

## Day 1 features

- Responsive dark dashboard with actual workspace counts and language distribution.
- Import public GitHub repos using a URL or owner/repository. Search public GitHub, filter and sort imported repositories, switch grid/list views and remove or refresh imports.
- SQLite persistence for each browser's workspace.
- Branch and directory navigation, safe text previews (up to 256 KB), README preview and paginated commit history.
- Optional GitHub OAuth with server-side sessions, logout and public account repository listing.
- API validation, network timeouts, rate-limit errors, and loading, empty and error states.
- Pytest and Vitest tests; GitHub Actions tests and builds on every push and pull request.

Private repos, AI analysis, automated review and security scanning are not yet supported. Analysis scores remain unavailable until implemented.

## Technology

React 19 · TypeScript · Vite · Lucide · Python · FastAPI · SQLite · GitHub REST API · Pytest · Vitest · GitHub Actions.

## Setup and run

Requires Python 3.11+ and Node.js 22+. Run from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --reload --port 8000
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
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

```sh
python -m pytest backend/tests -q
cd frontend
npm install
npm test
npm run build
```

GitHub API tests use mocked responses to avoid requiring authentication or depending on API rate limits.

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
