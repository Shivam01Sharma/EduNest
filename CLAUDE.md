# EduNest

Multi-tenant school platform with an AI assistant and a student risk model.
Read `docs/SPEC.md` for product and technical details.

## Status

| Phase | State |
|---|---|
| 1 Foundation | Done: 110 tests pass (`python -m scripts.check`, 2026-12-31) |
| 2 Risk model | Not started. Blocked on this laptop until xgboost can run, see below |
| 3 to 9 | Not started |

## Commands

Run from `backend/`. Always use `uv run python -m ...`: Smart App Control blocks the small
`.exe` launchers of tools such as pytest and alembic.

```
uv run python scripts/make_env.py              # once: create .env with random passwords
uv sync
uv run python -m scripts.localdb start         # project database on port 55432 (stop, status)
uv run python -m scripts.bootstrap             # roles and database (--recreate deletes the data)
uv run python -m alembic upgrade head
uv run python -m app.seed                      # demo data (--reset replaces it)
uv run python -m uvicorn app.main:app --reload # http://localhost:8000/docs
uv run python -m scripts.check                 # lint, format, migration drift, all tests
```

With Docker, `docker compose up -d` replaces `scripts.localdb start`.
Demo logins: `admin`, `teacher1`..`teacher12`, `parent1`.. at `neem-valley.example`,
`lotus-lake.example` or `banyan-hill.example`. Password: `DEMO_PASSWORD` in `.env`.

## Folders

- `backend/app` API: `scope.py` role limits, `db.py` school setting, `security.py` login, `seed.py`
- `backend/migrations`, `backend/scripts`, `backend/tests`
- `docs/` specification
- Created when their phase starts: `ml/` training, `data/` data scripts, `evals/` test questions,
  `results/` measured results, `web/` website

## Rules

- No TODOs, stubs or invented results. Metrics are written only by scripts into `results/*.json`
  with date, commit and command.
- Never tune on test data. Report bad results as they are.
- Every school-owned row has `school_id`. Isolation is enforced in PostgreSQL with row-level
  security as well as in code. A new table needs a policy with FORCE; the tests check this.
- Demo schools, people and notices are fictional and labelled as demo data.
- Risk scores are visible to admins and to teachers for their own classes, never to parents.
- Secrets stay in `.env`. `.env.example` lists the names.
- Test on real PostgreSQL, never SQLite. Commit in small steps. Ask before pushing.

## This laptop

- Smart App Control is on. Do not disable or bypass it.
- Works: signed python.org Python 3.12, PostgreSQL 18, psycopg, torch, scikit-learn, ruff, Node 24.
- Blocked: `xgboost.dll`, uv's own Python builds, launcher `.exe` files.
- Missing: Docker, WSL, and the pgvector extension (needed in Phase 3).
- `docker-compose.yml` has not been run yet, because Docker is not installed.
