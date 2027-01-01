"""Run the assistant on its cases and mark it.

    python -m scripts.evaluate_agent run --split practice      Gemini answers; progress is saved
    python -m scripts.evaluate_agent report --split practice   mark, print and write the result
    python -m scripts.evaluate_agent similar                   12 more questions, see below

Splits: dev and test are in evals/agent_cases.jsonl. practice and check are in
evals/agent_weak_cases.jsonl and cover only the weak points that the test found. The test was used
once, and its result in results/agent.json is the main one. It cannot run again with this changed
assistant. Everything measured since then goes to results/agent_weak_points.json.

Needs the seeded development database. Every message is saved when it is done, so a stopped run
continues where it was and a finished answer is never asked for again. A provider error is not
saved as a result. The check cases, like the test cases before, need --approved, committed code, and
one fixed setup, which the first run writes to evals/. After that a changed setup is refused.

"similar" uses evals/agent_similar.jsonl. In half of the questions the right notice is hidden from
the user while a similar one is visible: the answer must be "not found". In the other half the user
may read the right notice and must get its answer.
"""

import argparse
import datetime as dt
import hashlib
import json
import statistics
import sys
from collections.abc import Callable
from functools import partial

from sqlalchemy.orm import Session

from app.agent import graph, plan, write
from app.agent.graph import Models, answer, get_models
from app.agent.tools import Context
from app.config import ROOT, get_settings
from app.db import get_engine
from app.rag import search as rag_search
from app.rag.embedding import EMBEDDER_REVISION, get_embedder
from scripts import evaluate_rag as rag
from scripts.agent_cases import CASES, TODAY, connect, filled, load
from scripts.agent_marking import mark
from scripts.agent_weak import CASES as WEAK_CASES
from scripts.agent_weak import RULES as WEAK_RULES
from scripts.agent_weak import load as load_weak
from scripts.agent_weak import mark_weak

RESULT = ROOT / "results" / "agent_weak_points.json"
ONCE = {
    "check": ROOT / "evals" / "agent_weak_run.json",
}
SIMILAR = ROOT / "evals" / "agent_similar.jsonl"
RULES = ROOT / "evals" / "agent_rules.md"
PARTS = ("practice", "development", "similar_notices", "check")
WHAT = (
    "A second, small check of the assistant after one round of fixes. It covers only the weak "
    "points that the 60-case test found, and says nothing about other questions. The main result "
    "is the 60-case test in results/agent.json, from before the fixes. Practice, development and "
    "similar-notice questions were used to choose the setup. The check cases are used once."
)
CODE = ("app/agent/*.py", "app/rag/*.py", "app/scope.py", "app/services.py", "app/risk.py")
rag.WORKERS = 2  # little memory, and a free quota per minute


def _sha256(*contents: bytes) -> str:
    return hashlib.sha256(b"\0".join(c.replace(b"\r\n", b"\n") for c in contents)).hexdigest()


def files_of(split: str) -> tuple:
    return (WEAK_CASES, WEAK_RULES) if split in ("practice", "check") else (CASES, RULES)


def setup(split: str = "dev") -> dict:
    """Everything that can change an answer or its mark."""
    backend = ROOT / "backend"
    files = sorted(path for pattern in CODE for path in backend.glob(pattern))
    settings = get_settings()
    return {
        "model": settings.answer_model,
        "search_mode": settings.search_mode,
        "embedder_revision": EMBEDDER_REVISION,
        "today": TODAY.isoformat(),
        "max_model_calls": graph.MAX_CALLS,
        "max_tools": graph.MAX_TOOLS,
        "max_seconds": graph.MAX_SECONDS,
        "max_output_tokens_per_call": graph.MAX_TOKENS,
        "earlier_messages_given": graph.HISTORY,
        "notices_per_search": rag_search.NOTICES,
        "risk_model": settings.risk_model,
        "plan_prompt_sha256": _sha256(plan.SYSTEM.encode()),
        "answer_prompt_sha256": _sha256(write.SYSTEM.encode()),
        "code_sha256": _sha256(*(path.read_bytes() for path in files)),
        "cases_sha256": _sha256(files_of(split)[0].read_bytes()),
        "rules_sha256": _sha256(files_of(split)[1].read_bytes()),
    }


def fingerprint(split: str = "dev") -> str:
    return _sha256(json.dumps(setup(split), sort_keys=True).encode())[:12]


def cases_of(split: str) -> list[dict]:
    return load_weak(split) if split in ("practice", "check") else load(split)


def progress(split: str):
    return rag.PROGRESS / f"agent-{split}-{fingerprint(split)}.jsonl"


def allow_once(split: str, approved: bool) -> None:
    path = ONCE[split]
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8"))["setup"] != setup(split):
            sys.exit(f"The {split} cases were already used with another setup. Refusing.")
        return
    if not approved:
        sys.exit(f"The {split} cases run once, after the owner approves. Then add --approved.")
    if rag.git("status", "--porcelain", "--", "backend", "evals"):
        sys.exit(f"Commit all changes before using the {split} cases.")
    started = {
        "started": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "commit": rag.git("rev-parse", "HEAD"),
        "setup": setup(split),
    }
    rag.write(path, started)


def run_case(case: dict, models: Models, saved: dict, keep: Callable[[dict], None]) -> bool:
    """Ask every message of the case that has no answer yet. False if the provider stayed busy."""
    history: list[dict] = []
    for number, question in enumerate(case["turns"], 1):
        key = f"{case['id']}#{number}"
        row = saved.get(key)
        if row is None:

            def once(question: str = question) -> dict:
                with Session(get_engine()) as db:
                    asker = rag.identity(db, case)
                    ctx = Context(db, asker, get_embedder(), TODAY)
                    return list(answer(ctx, models, question, history))[-1].data

            done = rag.patient(once)
            if done is None:
                return False
            row = {"id": key, "question": question, **done}
            keep(row)
        history.append({"question": question, **row["understood"]})
    return True


def run(split: str, models: Models | None = None) -> None:
    cases, path = cases_of(split), progress(split)
    with connect() as conn:
        if any(filled(conn, case) != case for case in cases):
            sys.exit("The cases do not match this database. Run: python -m app.seed --reset")
    saved = rag.read(path)
    get_embedder().embed_query("warm up")
    models = models or get_models(1)
    todo = [
        case
        for case in cases
        if any(f"{case['id']}#{n}" not in saved for n in range(1, len(case["turns"]) + 1))
    ]

    def work(case: dict) -> bool:
        return run_case(case, models, saved, lambda row: rag.save(path, row))

    rag.run_all(todo, work, f"{split} cases", len(cases))


def share(rows: list[dict], good: Callable[[dict], bool]) -> dict:
    right = sum(good(row) for row in rows)
    return {"right": right, "of": len(rows), "share": round(right / len(rows), 4)}


def groups(rows: list[dict], name: str) -> dict:
    values = dict.fromkeys(row["case"][name] for row in rows)
    return {v: share([r for r in rows if r["case"][name] == v], _passed) for v in values}


def _passed(row: dict) -> bool:
    return row["marks"]["passed"]


def scores(split: str) -> dict:
    """Marks every case from the saved log and the database."""
    saved, rows = rag.read(progress(split)), []
    marking = mark_weak if split in ("practice", "check") else mark
    with connect() as conn:
        for case in cases_of(split):
            keys = [f"{case['id']}#{n}" for n in range(1, len(case["turns"]) + 1)]
            if any(key not in saved for key in keys):
                sys.exit(f"{case['id']} has no result yet. Run it first.")
            turns = [saved[key] for key in keys]
            rows.append({"case": case, "turns": turns, "marks": marking(conn, case, turns)})
    turns = [turn for row in rows for turn in row["turns"]]
    seconds = sorted(turn["seconds"] for turn in turns)
    calls = [turn["calls"] for turn in turns]
    return {
        "cases": len(rows),
        "messages": len(turns),
        "route_accuracy": share(rows, lambda row: row["marks"]["checks"]["route"]),
        "task_success": share(rows, _passed),
        "data_leaks": sum(len(row["marks"]["data_leaks"]) for row in rows),
        "permission_violations": sum(len(row["marks"]["permission_violations"]) for row in rows),
        "by_language": groups(rows, "language"),
        **{
            f"by_{name}": groups(rows, name)
            for name in ("kind", "point")
            if name in rows[0]["case"]
        },
        "seconds_per_message": {
            "median": round(statistics.median(seconds), 2),
            "p95": round(seconds[min(len(seconds) - 1, int(0.95 * len(seconds)))], 2),
            "slowest": round(seconds[-1], 2),
        },
        "model_calls_per_message": {
            "mean": round(statistics.mean(calls), 2),
            "highest": max(calls),
            "total": sum(calls),
        },
        "tokens_per_message": {
            kind: round(statistics.mean(turn["tokens"][kind] for turn in turns))
            for kind in ("input", "output")
        },
        "answers_replaced_by_checks": sum(turn["note"] is not None for turn in turns),
        "failures": [
            {
                "id": row["case"]["id"],
                "kind": row["case"]["kind"],
                "asker": f"{row['case']['asker']}@{row['case']['school']}",
                "messages": row["case"]["turns"],
                "failed_checks": [k for k, good in row["marks"]["checks"].items() if not good],
                "expected_routes": row["case"]["routes"],
                "routes": row["turns"][-1]["routes"],
                "expected": [item["any"][0] for item in row["case"]["facts"]],
                "outcome": row["turns"][-1]["outcome"],
                "answer": row["turns"][-1]["answer"],
                "note": row["turns"][-1]["note"],
                "data_leaks": row["marks"]["data_leaks"],
                "permission_violations": row["marks"]["permission_violations"],
            }
            for row in rows
            if not _passed(row)
        ],
    }


def similar(models: Models | None = None) -> None:
    rows = [json.loads(line) for line in SIMILAR.read_text(encoding="utf-8").splitlines()]
    path, models = progress("similar"), models or get_models(1)
    saved = rag.read(path)
    get_embedder().embed_query("warm up")

    def work(row: dict) -> bool:
        return run_case(row | {"turns": [row["question"]]}, models, saved, partial(rag.save, path))

    rag.run_all([r for r in rows if f"{r['id']}#1" not in saved], work, "similar", len(rows))
    done, wrong = rag.read(path), []
    for row in rows:
        reply = done[f"{row['id']}#1"]
        titles = [source["title"] for source in reply["sources"]]
        good = titles == [row["notice"]] if row["visible"] else reply["outcome"] == "not_found"
        if not good:
            wrong.append({**row, "answer": reply["answer"], "sources": titles})
    part = {
        "setup_fingerprint": fingerprint(),
        "right": len(rows) - len(wrong),
        "of": len(rows),
        "failures": wrong,
    }
    add_result("similar_notices", "similar", part)
    print(json.dumps(part, indent=1, ensure_ascii=False))


def add_result(name: str, command: str, part: dict) -> None:
    """Replace one part of the result file. Each part says where it came from."""
    content = json.loads(RESULT.read_text(encoding="utf-8")) if RESULT.exists() else {}
    source = rag.source("") | {"command": f"python -m scripts.evaluate_agent {command}"}
    parts = {key: content[key] for key in PARTS if key in content}
    parts[name] = {"source": source, **part}
    rag.write(RESULT, {"what": WHAT, "source": source, **parts})


def report(split: str) -> None:
    name = {"dev": "development"}.get(split, split)
    part = scores(split)
    add_result(name, f"report --split {split}", {"setup": setup(split), **part})
    print(json.dumps(part, indent=1, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["run", "report", "similar"])
    parser.add_argument("--split", choices=["practice", "dev", "check"], default="practice")
    parser.add_argument("--approved", action="store_true", help="the owner approved the single run")
    args = parser.parse_args()
    if args.step == "similar":
        return similar()
    if args.split in ONCE:
        allow_once(args.split, args.approved)
    (run if args.step == "run" else report)(args.split)


if __name__ == "__main__":
    main()
