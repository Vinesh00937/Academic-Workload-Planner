# Academic Workload Planner

![CI](https://github.com/Vinesh00937/Academic-Workload-Planner/actions/workflows/ci.yml/badge.svg)

Multi-user academic planning app (SZABIST Larkana, CSC3109 semester project). Students enter courses, tasks, deadlines,
effort, importance, prerequisites and daily study hours; the app calculates priorities, analyses workload, detects
conflicts, generates a study schedule and shows progress analytics.

**Stack:** Python 3.11+, FastAPI (REST + JWT), Streamlit (UI), SQLite, bcrypt, PyJWT, pytest, GitHub Actions.

## Quick start (clean machine)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_app.py                  # creates planner.db, seeds demo data, starts API + UI
```
Open <http://localhost:8501>. The API docs are at <http://localhost:8000/docs>.

Manual start (two terminals):
```bash
python -m app.db.seed --reset      # optional: (re)build demo data
uvicorn app.api.main:app --port 8000
streamlit run ui/app.py
```

## Demo accounts (demo data only)
| Role | Username | Password |
|---|---|---|
| Student (7 courses, 71 tasks) | `student1` | `Student1234` |
| Student (6 courses, 56 tasks) | `student2` | `Student5678` |
| Administrator | `admin` | `Admin12345` |

You can also create your own account on the *Create account* tab and enter your own data.

## Configuration (environment variables, all optional)
See `.env.example`. `JWT_SECRET` – if unset, a random secret is generated into `.jwt_secret` (git-ignored).
`JWT_EXPIRE_MINUTES` (default 60) – token lifetime; after expiry the UI returns to the login page.
`PLANNER_DB` – database file (default `planner.db`). `PLANNER_API_URL` – API address used by the UI.

## Run the tests
```bash
pytest                                   # 118 unit + integration tests, isolated temp databases
pytest --cov=app --cov-report=term       # with coverage
pytest tests/demo_failure                # deliberately failing test (CI red-build evidence)
python tools/gen_test_report.py          # regenerates docs/test_results.md (used by the STS)
```
Tests never touch `planner.db`; each test gets its own temporary SQLite file and a test-only JWT secret.

## Priority formula (SAPI - Slack-Adjusted Priority Index)
`R = E / C`, `S = D - R`, `U = 1 / (1 + e^(0.9 S))` (U = 1 if overdue), `W = 0.4 + 0.15 I`, `F = 1 + 0.12 ln(1 + E)`,
`B = 1 + 0.1 min(blocked, 5)`, **`SAPI = clamp(100 · U · W · F · B, 0, 100)`**. Full derivation in `docs/SDS.md`.

## Project layout
```
app/api            FastAPI routes (thin)         ui/app.py, ui/views   Streamlit pages
app/services       business logic (pure)         ui/components         API client + theme
app/repositories   SQL, always filtered by user  tests/unit, integration
app/core, app/db   config, JWT, schema, seed     docs/                 SRS, SDS, STS, diagrams
.github/workflows  CI
```

## Team / Git workflow
Work in feature branches, open pull requests into `main`; CI must be green before merging. Suggested split for three
members: (1) auth, JWT, authorization, admin; (2) tasks, courses, dependencies, priority, analytics; (3) workload,
conflicts, scheduler and the Streamlit UI. Each member commits their own modules.
## Team Members
- Vinesh Kumar (2412194)
- Shaheer Ahmed (2412187)
- Susheel Kumar (2412189)

App verification: Dashboard and Tasks checked by Shaheer Ahmed on 21 December 2026.