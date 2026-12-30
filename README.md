# CodePilot AI

**Your AI-powered software engineering companion.**

CodePilot AI is an open-source developer workspace designed to help developers explore GitHub repositories, review source code, identify bugs and security risks, and improve software quality.

> Project status: Early development. The initial scaffold includes a FastAPI health endpoint, React application shell, and continuous integration. AI features and GitHub integration are planned.

## Technology stack

- React, TypeScript, Vite
- Python, FastAPI, SQLite (planned persistence)
- GitHub REST API
- Ruff, Bandit, Semgrep and optional LLM integration (planned)
- Pytest, Vitest and GitHub Actions

## Project layout

```text
backend/app/       FastAPI services
backend/tests/     API tests
frontend/src/     React application and tests
docs/             Development roadmap
.github/workflows/ Continuous integration
```

## Run locally

Requires Python 3.11+ and Node.js 22+.

Backend (run from the repository root):

```sh
python -m venv .venv
# Activate the environment for your operating system.
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --reload --port 8000
```

Frontend (in a separate terminal):

```sh
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The API health endpoint is http://localhost:8000/api/health and API documentation is http://localhost:8000/docs.

## Tests

```sh
python -m pytest backend/tests -q
cd frontend
npm install
npm test
npm run build
```

## Roadmap

See [the five-day development plan](docs/ROADMAP.md). GitHub integration will default to read-only access; repository code will never be executed by the analysis service. Future suggested fixes require user approval.

## License

Licensed under the [MIT License](LICENSE).
