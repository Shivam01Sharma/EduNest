# EduNest

Multi-tenant school platform with an AI assistant and a student risk model.
Read `docs/SPEC.md` for product and technical details.

## Status

| Phase | State |
|---|---|
| 1 Foundation | Done |
| 2 Risk model | Done: XGBoost 1.0.0, test ROC-AUC 0.769 (validation 0.819). See `docs/MODEL_CARD.md` |
| 3 RAG | Done: 96 of 100 test questions correct; Ragas faithfulness 0.9649 on a sample of 40. See `results/rag.json` |
| 4 Fine-tuning | Done: the fine-tuned model lost (test MRR 0.8284, original 0.8621), so the original stays. See `docs/SEARCH_MODEL.md` |
| 5 Agent | Done: 55 of 60 test cases right, route 60 of 60, 0 data leaks, 0 permission violations. Five failures and s04 are known and not fixed. See `docs/ASSISTANT.md` |
| 6 Web app | Done: all pages for teacher, parent and admin, The Wall and Proof |
| P6 Design | Done: logo, drawn school, new design of every page, Features and School login. See `docs/PAGES.md` |
| P7 Levels and classes | Done: IDs with limits, CSV import, staff levels, classes, timetable with substitutes, settings, history. See `docs/SPEC.md` |
| P8 Student login and homework | Not started |
| P9 Teacher, head, principal | Not started |
| P10 Parent, admin, notices, reports | Not started |
| P11 Applications, super admin, plans | Not started |
| P12 Live classes | Not started |
| P13 Library, quizzes, exam hall | Not started |
| P14 Campus and school life | Not started |
| P15 Messages, leave, admissions | Not started |
| P16 Final polish | Not started |
| P17 AI checks, full testing | Not started |
| P18 Docker, CI, monitoring, security | Not started |
| P19 Online demo | Not started |
| P20 README, interview notes, resume | Not started |

All checks: 1,308 tests pass on PostgreSQL 16 (`python -m scripts.check`, 2027-01-02), and in `web/`
13 unit and 42 browser tests (2027-01-02).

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
uv run python -m app.seed_base                 # adds levels, departments, bell times to existing demo data
uv run python -m uvicorn app.main:app --reload # http://localhost:8000/docs
uv run python -m scripts.check                 # backend and ml: lint, format, drift, all tests
uv run python -m scripts.check people levels   # only lint, format and these test files
uv run python -m scripts.keep_check restore    # database for the 16 waiting AI cases, see docs/ASSISTANT.md
```

Risk model, from `ml/`. The saved model is in Git, so these are needed only to rebuild it.

```
python ../data/download_oulad.py               # once: 45 MB into data/raw (not in Git)
uv sync
uv run python -m risk.train                    # about 1 minute; validation only
uv run python -m risk.evaluate                 # final test; refuses a second run per version
uv run python -m risk.shift                    # how courses changed between years
uv run python -m risk.demo_records             # invented records for the demo schools
```

Notice answers, from `backend/`. Install the evaluation tools with `uv sync --group evals`.

```
uv run python -m scripts.evaluate_rag retrieval --split dev   # also: answers, judge, report
```

Assistant, from `backend/`. The free Gemini limit is 15 calls a minute.

```
uv run python -m scripts.agent_cases check                    # cases still match the database
uv run python -m scripts.evaluate_agent run --split dev       # then: report --split dev
uv run python -m scripts.evaluate_agent similar               # 12 questions with a look-alike notice
```

Search model, from `ml/`, after `uv sync --group search`. Not needed to run the app.

```
uv run python -m search.benchmark              # sizes and closest pairs between the parts
uv run python -m search.train                  # needs a GPU: use ml/notebooks/train_search_model.ipynb
uv run python -m search.receive <zip>          # checks the model that came back from Colab
uv run python -m search.evaluate               # final test; refuses a second run
uv run python -m search.export                 # ONNX copy of the chosen model in models/
```

Website, from `web/`. Memory is low: do not run the dev server, a build and the tests together.
On battery the laptop is slower and browser tests can run out of time; plug it in and run them alone.

```
npm install
npm run dev                                    # http://localhost:3000, needs the API on port 8000
npm run lint ; npm run types ; npm run unit
npm run build ; npm run e2e                    # browser tests in Edge; they start their own test API
```

The browser tests use `scripts.web_testapi`: the real API on database `edunest_web_test`, with a fake
model. They also start the site without result files, on port 3011. If port 3010 is in use, set `WEB_PORT`. `python -m scripts.web_sample` (from `backend/`) rebuilds the landing page's saved answers.

With Docker, `docker compose up -d` replaces `scripts.localdb start`.
Demo logins: `admin`, `principal`, `viceprincipal`, `head1`..`head3`, `teacher1`..`teacher12`, `parent1`.. at `neem-valley.example`,
`lotus-lake.example` or `banyan-hill.example`. Password: `DEMO_PASSWORD` in `.env`.

## Folders

- `backend/app` API: `scope.py` role limits, `db.py` school setting, `security.py` login, `seed.py`
- `backend/app/routers`: `people.py` IDs and import, `building.py` classes and settings, `timetable.py`;
  `changes.py` history and clear conflicts; `seed_base.py` the demo school's levels
- `backend/app/risk.py` scores and reasons
- `ml/risk` features, training, test; `ml/artifacts` saved models; `data/` download script;
  `results/` measured results
- `backend/migrations`, `backend/scripts`, `backend/tests`
- `ml/search` search benchmark, fine-tuning, export; `evals/search` its questions; `models/` (not in Git)
- `docs/` specification, `PAGES.md` (every page, its API and shared parts), data credits, model card, search model result, assistant result
- `backend/app/rag` notice search and answers; `backend/scripts/evaluate_rag.py` evaluation
- `backend/app/agent` LangGraph assistant; `backend/app/services.py` reads shared with the API;
  `backend/scripts/agent_*.py` its cases and marking
- `evals/` questions, judge sample, test setup; `evals/progress/` saved work (not in Git)
- `web/app` pages, `web/components`, `web/lib` helpers, `web/content` saved answers, `web/tests`

## Rules

- No TODOs, stubs or invented results. Metrics are written only by scripts into `results/*.json`
  with date, commit and command.
- Never tune on test data. Report bad results as they are. The 2014J test set has been used for
  risk 1.0.0; ideas that came from its results need new test data.
- The 100 notice test questions have been used once, with the setup in `evals/test_run.json`. Do not
  change the questions, the marking, or tune on their results. A changed setup is refused.
- The 339 search test questions in `evals/search/test.txt` have been used once. Do not change them,
  train again or change settings because of their results. A new attempt needs a new test.
- The 60 assistant test cases (`t` in `evals/agent_cases.jsonl`) have been used once, with the setup in
  `evals/agent_test_run.json`. Do not change them, the marking, or tune on their results. A fix for
  their failures needs new test cases. Rules: `evals/agent_rules.md`.
- The risk test used 8,729 unseen records. Never write "ROC-AUC on 32,000+ records".
- Every school-owned row has `school_id`. Isolation is enforced in PostgreSQL with row-level
  security as well as in code. A new table needs a policy with FORCE; the tests check this.
- Demo schools, people and notices are fictional and labelled as demo data.
- Risk scores are visible to admins and to teachers for their own classes, never to parents.
- Public API addresses are listed in `tests/test_auth.py`. The Wall takes only its fixed questions and
  attacks, never text from a visitor.
- Secrets stay in `.env`. `.env.example` lists the names.
- Test on real PostgreSQL, never SQLite. Commit in small steps. Ask before pushing.

## This laptop

- Smart App Control is on. Do not disable or bypass it.
- Works: signed python.org Python 3.12, PostgreSQL 16.15 with pgvector 0.8.6, psycopg, torch, ruff, Node 24.
- Works at these tested versions, so keep the pins: scikit-learn 1.5.2, xgboost 2.0.3, numpy 2.2.6,
  pandas 2.3.3, shap 0.54.1, mlflow 3.19.0, pyarrow 21.0.0, regex 2025.11.3.
- Blocked: some newer library files, uv's own Python builds, launcher `.exe` files. If a library
  is blocked, stop and tell the owner.
- `scikit-network` (a Ragas dependency) is blocked, so a uv override leaves it out (owner approved,
  2026-12-31). Ragas needs it only to generate test questions; ours are written by hand.
- Project database: programs in `.pg16/pgsql` (`PG_BIN` in `.env`), data in `.pgdata16`. pgvector has
  no official Windows build for the installed PostgreSQL 18, which is left alone. The old `.pgdata`
  stays until the owner approves deleting it. Sources: EnterpriseDB 16.15-1 binaries zip and
  conda-forge `pgvector-0.8.6-h2466b09_0.conda`, SHA-256
  `5730998991a2b7349c4253ed7881f339bd43d005949b655edc616cca8caf21dd`.
- Also works: Next.js 16.5.3 with Turbopack, Tailwind 4.3.5, Playwright 1.66.1 with the installed Edge.
  TypeScript stays at 5.9 and ESLint at 9, which the Next.js lint rules support.
- Also works: pillow 13.0.0, which redraws school logos.
- Also works: onnxruntime 1.32.0, onnx 1.24.0. Training the search model needs too much memory here.
- Missing: Docker and WSL.
- `docker-compose.yml` has not been run yet, because Docker is not installed.
