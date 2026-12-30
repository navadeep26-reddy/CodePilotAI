# Five-day MVP roadmap

| Day | Deliverables |
| --- | --- |
| 1 | Responsive dashboard, public GitHub repo imports, explorer, optional OAuth, SQLite and CI |
| 2 | AI code review, Ruff analysis, bug detection, explainable code quality scores |
| 3 | Security scanner, suggested code fixes, repository-aware assistant |
| 4 | Unit test and README generation, optional architecture visualization and PR review |
| 5 | Integration tests, analytics, reports, deployment, documentation and demo |

## Day 1 status

Implemented: public repo browsing, import and removal, metadata refresh, filtering, sorting, branch selector, commits, safe file and README preview, SQLite workspace persistence and optional public-only OAuth setup. OAuth sign-in requires user-created credentials and an end-to-end check; private repositories are deferred. See the CI run for test status.

## Remaining acceptance criteria

- Day 2: Produce actionable findings with paths, line numbers and evidence.
- Day 3: Report real security findings; protect secrets and require approval for code edits.
- Day 4: Generate usable tests and documentation and validate outputs safely.
- Day 5: Run CI, verify core flows and publish a working demo if hosting and AI credentials are available.

Prioritize Python analysis for the MVP. Keep unfinished features clearly labeled.

## Day 2 status

Implemented Ruff-backed Python scanning, immutable commit snapshots, bounded scan coverage, rule-level findings, heuristic score, bug detector, persistent JSON reports and optional model-assisted review. AI inference requires a configured compatible endpoint; provider tests use mocks. Static analysis never executes repository code. Day 3 focuses on dedicated security scanning and the code assistant.
