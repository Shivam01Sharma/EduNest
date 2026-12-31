"""Measure notice search and answers on evals/questions.jsonl.

    python -m scripts.evaluate_rag retrieval --split dev     four kinds of search, no AI calls
    python -m scripts.evaluate_rag answers --split dev       Gemini answers, checked by code
    python -m scripts.evaluate_rag check-judge               can the judge see a wrong fact?
    python -m scripts.evaluate_rag sample                    choose the test questions to judge
    python -m scripts.evaluate_rag judge --split test        Ragas scores from the judge model
    python -m scripts.evaluate_rag report                    write results/rag.json

Needs the seeded development database. Work is saved after every question in evals/progress, so a
stopped run continues where it was. A provider error is never saved as a result. The first test
run writes evals/test_run.json; after that, a changed setup is refused on the test questions.
"""

import argparse
import asyncio
import datetime as dt
import hashlib
import json
import random
import re
import statistics
import subprocess
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from threading import Lock

import psycopg
from langchain_core.runnables import Runnable, RunnableLambda
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import ROOT, get_settings
from app.db import get_engine, lookup, set_school
from app.models import User
from app.rag import index
from app.rag import search as rag_search
from app.rag.answer import SYSTEM, ProviderError, ask, get_writer
from app.rag.embedding import EMBEDDER_REVISION, RERANKER_REVISION, get_embedder, get_reranker
from app.rag.search import search
from app.security import Identity

QUESTIONS = ROOT / "evals" / "questions.jsonl"
PROGRESS = ROOT / "evals" / "progress"
TEST_RUN = ROOT / "evals" / "test_run.json"
RESULT = ROOT / "results" / "rag.json"
JUDGE_PAIRS = ROOT / "evals" / "judge_pairs.json"
JUDGE_CHECK = ROOT / "results" / "judge_check.json"
SAMPLE = ROOT / "evals" / "judge_sample.json"
MARKING = ROOT / "evals" / "marking_review.json"  # answers the marking code got wrong, if any
JUDGE = "gemini-3.1-flash-lite"  # not the answer model, so no model grades itself
CLEARLY_LOWER = 0.3  # decided before the judge check was run
SAMPLE_SIZE, SEED = 40, 2026
MODES = ("meaning", "keyword", "hybrid", "hybrid_rerank")
TODAY = dt.date(2026, 12, 31)  # fixed, so that "now" means the same in every run
WORKERS = 4
WAITS = (10, 20, 40, 60, 60)  # seconds between tries when the provider is busy
MONTHS = "january february march april may june july august september october november december"
_save_lock = Lock()


class DailyLimit(Exception):
    """The free daily quota is used up. Continue tomorrow with the same command."""


# Checking answers without AI


def normal(text: str) -> str:
    """Same form for "January 10th, 2027" and "10 January", and for "4,200" and "4200"."""
    text = re.sub(r"(?<=\d),(?=\d)", "", text.lower())
    names, day = MONTHS.replace(" ", "|"), r"(\d{1,2})(?:st|nd|rd|th)?"
    text = re.sub(rf"\b({names}) {day}\b", r"\2 \1", text)
    text = re.sub(rf"\b{day} (?:of )?({names})\b", r"\1 \2", text)
    return " ".join(text.split())


def says(text: str, fact: str) -> bool:
    return re.search(rf"(?<![\w]){re.escape(normal(fact))}(?![\w])", normal(text)) is not None


def verdict(question: dict, found: bool, text: str) -> bool:
    """Right if every fact is stated and no wrong one is; or honestly not found."""
    if not question["answerable"]:
        return not found
    return (
        found
        and all(any(says(text, option) for option in fact) for fact in question["facts"])
        and not any(says(text, wrong) for wrong in question["wrong"])
    )


# Setup


def load_questions(split: str) -> list[dict]:
    rows = [json.loads(line) for line in QUESTIONS.read_text(encoding="utf-8").splitlines()]
    return [row for row in rows if row["split"] == split]


def setup(mode: str) -> dict:
    """Everything that can change an answer. Its hash names the progress files."""
    return {
        "search_mode": mode,
        "answer_model": get_settings().answer_model,
        "judge_model": JUDGE,
        "embedder_revision": EMBEDDER_REVISION,
        "reranker_revision": RERANKER_REVISION,
        "chunk_size": index.CHUNK_SIZE,
        "chunk_overlap": index.CHUNK_OVERLAP,
        "candidates": rag_search.CANDIDATES,
        "notices_given": rag_search.NOTICES,
        "prompt_sha256": hashlib.sha256(SYSTEM.encode()).hexdigest(),
        "questions_sha256": hashlib.sha256(QUESTIONS.read_bytes()).hexdigest(),
    }


def fingerprint(mode: str) -> str:
    parts = setup(mode)
    del parts["judge_model"]  # the judge does not change the answers
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:12]


def git(*args: str) -> str:
    return subprocess.run(  # noqa: S603
        ["git", *args],  # noqa: S607
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def allow_test(mode: str) -> None:
    """The test questions are for one final setup, with all code committed."""
    if TEST_RUN.exists():
        used = json.loads(TEST_RUN.read_text(encoding="utf-8"))
        if used["setup"] != setup(mode):
            sys.exit("The test questions were already used with another setup. Refusing.")
        return
    if git("status", "--porcelain", "--", "backend", "evals"):
        sys.exit("Commit all changes before using the test questions.")
    started = {
        "fingerprint": fingerprint(mode),
        "started": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "commit": git("rev-parse", "HEAD"),
        "setup": setup(mode),
    }
    TEST_RUN.write_text(json.dumps(started, indent=2) + "\n", encoding="utf-8", newline="\n")


def read(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return {row["id"]: row for row in rows}


def save(path: Path, row: dict) -> None:
    with _save_lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def progress(kind: str, split: str, mode: str) -> Path:
    judge_name = f"-{JUDGE}" if kind == "judge" else ""
    return PROGRESS / f"{kind}-{split}-{fingerprint(mode)}{judge_name}.jsonl"


def identity(db: Session, question: dict) -> Identity:
    email = f"{question['asker']}@{question['school']}.example"
    with lookup(db, "app.login_email", email):
        user = db.scalar(select(User).where(User.email == email))
    if user is None:
        sys.exit("Demo data is missing. Run: python -m app.seed")
    result = Identity(user.id, user.school_id, user.role, user.full_name, user.email)
    set_school(db, user.school_id)
    return result


def notice_schools() -> dict[int, int]:
    """Which school owns each notice, read as superuser to check the API's own limits."""
    settings = get_settings()
    with psycopg.connect(
        host=settings.pg_host,
        port=settings.pg_port,
        dbname=settings.pg_database,
        user=settings.pg_superuser,
        password=settings.pg_superuser_password.get_secret_value(),
    ) as conn:
        return dict(conn.execute("SELECT id, school_id FROM notices").fetchall())


# Provider limits


def reason(message: str) -> str:
    """Only the error code, limit name and size: short, and never any secret."""
    found = re.findall(
        r"\b[45]\d\d [A-Z_]+|GenerateRequests\w+|GenerateContent\w+|quotaValue\W+\d+", message
    )
    return ", ".join(dict.fromkeys(found)) or "other error"


def patient[T](call: Callable[[], T], sleep: Callable[[float], None] = time.sleep) -> T | None:
    """Wait and try again when the provider is busy. None means it stayed busy: try later."""
    for wait in (*WAITS, None):
        try:
            return call()
        except Exception as error:
            message = f"{error} {error.__cause__}"
            print("provider:", reason(message), file=sys.stderr, flush=True)
            if "PerDay" in message:
                raise DailyLimit from error
            busy = re.search(
                r"\b(429|500|502|503|504)\b|time.?out|timed out|Connect", message, re.I
            )
            if not busy and not isinstance(error, ProviderError):
                raise
            if wait is None:
                return None
            asked = re.search(r"retry(?:Delay|\s+in)\W+(\d+)", message)
            sleep(max(wait, int(asked[1]) + 1) if asked else wait)
    return None


def run_all(todo: list[dict], work: Callable[[dict], None], label: str, total: int) -> None:
    """Run the questions side by side. On the daily limit, stop and say how many are done."""
    limit = False

    def one(question: dict) -> bool:
        nonlocal limit
        if limit:
            return False
        try:
            return work(question)
        except DailyLimit:
            limit = True
            return False

    with ThreadPoolExecutor(WORKERS) as pool:
        finished = sum(pool.map(one, todo))
    done = total - len(todo) + finished
    print(f"{label}: {done} of {total} questions done")
    if limit:
        sys.exit("Daily limit reached. Progress is saved; run the same command again tomorrow.")
    if done < total:
        sys.exit("The provider stayed busy for some questions. Run the same command again.")


# Steps


def retrieval(split: str, mode: str) -> None:
    questions = [q for q in load_questions(split) if q["answerable"]]
    embedder, reranker = get_embedder(), get_reranker()
    path = progress("retrieval", split, mode)
    path.unlink(missing_ok=True)  # quick and repeatable, so always measured again
    with Session(get_engine()) as db:
        user = identity(db, questions[0])
        search(db, user, "warm up", embedder, reranker, "hybrid_rerank")
        for question in questions:
            user, row = identity(db, question), {"id": question["id"]}
            for kind in MODES:
                start = time.perf_counter()
                hits = search(db, user, question["question"], embedder, reranker, kind, limit=10)
                seconds = time.perf_counter() - start
                row[kind] = {"titles": [hit.title for hit in hits], "seconds": round(seconds, 4)}
            save(path, row)
    print(json.dumps(retrieval_scores(split, mode), indent=1))


def answers(split: str, mode: str, writer: Runnable | None = None) -> None:
    questions, path = load_questions(split), progress("answers", split, mode)
    done, schools = read(path), notice_schools()
    embedder = get_embedder()
    reranker = get_reranker() if mode == "hybrid_rerank" else None
    writer = writer or get_writer(1)

    def work(question: dict) -> bool:
        clock = {}

        def timed(value):
            start = time.perf_counter()
            result = writer.invoke(value)
            clock["model"] = time.perf_counter() - start
            return result

        def once():
            with Session(get_engine()) as db:
                user = identity(db, question)
                found = ask(
                    db,
                    user,
                    question["question"],
                    embedder,
                    RunnableLambda(timed),
                    reranker,
                    mode,
                    TODAY,
                )
                return user, found

        result = patient(once)
        if result is None:
            return False
        user, answer = result
        given = {hit.notice_id for hit in answer.hits}
        save(
            path,
            {
                "id": question["id"],
                "found": answer.found,
                "reason": answer.reason,
                "answer": answer.text,
                "sources": [{"title": s.title, "quote": s.quote} for s in answer.sources],
                "contexts": [f"{hit.title}\n" + "\n".join(hit.parts) for hit in answer.hits],
                "correct": verdict(question, answer.found, answer.text),
                "other_school_notices": sum(schools[i] != user.school_id for i in given),
                "model_seconds": round(clock.get("model", 0), 3),
            },
        )
        return True

    todo = [question for question in questions if question["id"] not in done]
    run_all(todo, work, f"{split} answers", len(questions))


def make_judge():
    """The three Ragas metrics with a fixed judge. Similarity uses the local E5 model."""
    from google import genai
    from ragas.cache import DiskCacheBackend
    from ragas.embeddings.base import BaseRagasEmbedding
    from ragas.llms import llm_factory
    from ragas.metrics.collections import AnswerRelevancy, ContextPrecision, Faithfulness

    class LocalEmbedding(BaseRagasEmbedding):
        def embed_text(self, text: str, **kwargs) -> list[float]:
            return get_embedder().embed_query(text)

        async def aembed_text(self, text: str, **kwargs) -> list[float]:
            return self.embed_text(text)

    client = genai.Client(api_key=get_settings().gemini_api_key.get_secret_value())
    cache = DiskCacheBackend(str(PROGRESS / f"cache-{JUDGE}"))  # a finished call is never repeated
    llm = llm_factory(JUDGE, provider="google", client=client, cache=cache)
    faithfulness, precision = Faithfulness(llm=llm), ContextPrecision(llm=llm)
    # The judge is almost deterministic, so asking the same thing three times adds only cost.
    relevancy = AnswerRelevancy(llm=llm, embeddings=LocalEmbedding(), strictness=1)

    def score(question: dict, row: dict) -> dict[str, Callable]:
        asked, text, contexts = question["question"], row["answer"], row["contexts"]
        calls = {}
        if row["found"]:
            calls["faithfulness"] = partial(
                faithfulness.ascore, user_input=asked, response=text, retrieved_contexts=contexts
            )
            calls["answer_relevancy"] = partial(relevancy.ascore, user_input=asked, response=text)
        if question["answerable"]:
            calls["context_precision"] = partial(
                precision.ascore,
                user_input=asked,
                reference=question["answer"],
                retrieved_contexts=contexts,
            )
        return calls

    return score


def to_judge(split: str, questions: list[dict], replies: dict[str, dict]) -> list[dict]:
    if split == "test":
        chosen = set(json.loads(SAMPLE.read_text(encoding="utf-8"))["ids"])
        return [q for q in questions if q["id"] in chosen]
    return [q for q in questions if q["answerable"] or replies[q["id"]]["found"]]


def write(path: Path, content: dict) -> None:
    text = json.dumps(content, indent=2, ensure_ascii=False, allow_nan=False)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {path.name}")


def source(command: str) -> dict:
    return {
        "date": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "commit": git("rev-parse", "HEAD"),
        "uncommitted_code": bool(git("status", "--porcelain", "--", "backend")),
        "command": f"python -m scripts.evaluate_rag {command}",
    }


def sample() -> None:
    """Chosen before the test run, only from questions that have an answer."""
    if SAMPLE.exists() or TEST_RUN.exists():
        sys.exit("The sample is already chosen.")
    ids = [q["id"] for q in load_questions("test") if q["answerable"]]
    chosen = sorted(random.Random(SEED).sample(ids, SAMPLE_SIZE))  # noqa: S311
    write(SAMPLE, {"seed": SEED, "chosen_from": len(ids), "judge_model": JUDGE, "ids": chosen})


def check_judge(mode: str, score: Callable | None = None) -> None:
    """Give the judge right answers and copies with one wrong fact. It must see the difference."""
    plan = json.loads(JUDGE_PAIRS.read_text(encoding="utf-8"))
    questions = {q["id"]: q for q in load_questions("dev")}
    replies, score = read(progress("answers", "dev", mode)), score or make_judge()

    def pair(change: dict) -> dict | None:
        reply, values = replies[change["id"]], {}
        if not reply["correct"] or reply["answer"].count(change["right"]) != 1:
            raise ValueError(f"{change['id']} does not fit the plan")
        wrong = reply["answer"].replace(change["right"], change["wrong"])
        for name, text in (("right", reply["answer"]), ("wrong", wrong)):
            calls = score(questions[change["id"]], reply | {"answer": text})
            result = patient(lambda calls=calls: asyncio.run(calls["faithfulness"]()))
            if result is None:
                return None
            values[name] = {"answer": text, "faithfulness": round(float(result.value), 4)}
        drop = values["right"]["faithfulness"] - values["wrong"]["faithfulness"]
        return {"id": change["id"], **values, "clearly_lower": drop >= CLEARLY_LOWER}

    try:
        with ThreadPoolExecutor(WORKERS) as pool:
            pairs = list(pool.map(pair, plan))
    except DailyLimit:
        sys.exit("Daily limit reached. Finished calls are saved; run again tomorrow.")
    if None in pairs:
        sys.exit("The provider stayed busy. Run the same command again.")
    seen, needed = sum(row["clearly_lower"] for row in pairs), 10
    write(
        JUDGE_CHECK,
        {
            "what": "Can the judge see one wrong fact? Correct development answers against copies "
            "with one changed date, time or amount.",
            "source": source("check-judge"),
            "judge_model": JUDGE,
            "rule": f"At least {needed} of {len(pairs)} wrong copies score {CLEARLY_LOWER} lower",
            "clearly_lower": seen,
            "of": len(pairs),
            "passed": seen >= needed,
            "pairs": pairs,
        },
    )
    print(f"{seen} of {len(pairs)} wrong copies scored clearly lower")


def judge(split: str, mode: str, score: Callable | None = None) -> None:
    questions = load_questions(split)
    replies, path = read(progress("answers", split, mode)), progress("judge", split, mode)
    if len(replies) < len(questions):
        sys.exit("Finish the answers step first.")
    questions = to_judge(split, questions, replies)
    done, score = read(path), score or make_judge()

    def work(question: dict) -> bool:
        row = {"id": question["id"]}
        for name, call in score(question, replies[question["id"]]).items():
            result = patient(lambda call=call: asyncio.run(call()))
            if result is None:
                return False
            value = float(result.value)
            row[name] = None if value != value else round(value, 4)  # NaN: nothing to judge
        save(path, row)
        return True

    todo = [question for question in questions if question["id"] not in done]
    run_all(todo, work, f"{split} judge", len(questions))


# Scores


def mean(values) -> float | None:
    values = [value for value in values if value is not None]
    return round(statistics.fmean(values), 4) if values else None


def seconds(values: list[float]) -> dict:
    values = sorted(values)
    return {
        "median": round(statistics.median(values), 3),
        "p95": round(values[max(0, round(0.95 * len(values)) - 1)], 3),
    }


def retrieval_scores(split: str, mode: str) -> dict:
    wanted = {q["id"]: q["notices"] for q in load_questions(split)}
    rows, scores = read(progress("retrieval", split, mode)), {}
    for kind in MODES:
        recall, reciprocal = [], []
        for number, row in rows.items():
            titles = row[kind]["titles"]
            recall.append(statistics.fmean(title in titles[:5] for title in wanted[number]))
            first = next((i for i, title in enumerate(titles, 1) if title in wanted[number]), None)
            reciprocal.append(1 / first if first else 0)
        scores[kind] = {
            "recall_at_5": mean(recall),
            "mrr_at_10": mean(reciprocal),
            "search_seconds": seconds([row[kind]["seconds"] for row in rows.values()]),
        }
    return {"questions": len(rows), "modes": scores}


def answer_scores(split: str, mode: str) -> dict:
    questions = {q["id"]: q for q in load_questions(split)}
    rows = read(progress("answers", split, mode))
    judged = read(progress("judge", split, mode))
    searched = read(progress("retrieval", split, mode))

    def share(ids: list[str], test: Callable[[str], bool]) -> dict:
        passed = sum(test(i) for i in ids)
        return {"passed": passed, "of": len(ids), "rate": mean([passed / len(ids)] if ids else [])}

    def right(i: str) -> bool:
        return rows[i]["correct"]

    def cited(i: str) -> bool:
        return set(questions[i]["notices"]) <= {s["title"] for s in rows[i]["sources"]}

    ids = list(rows)
    answerable = [i for i in ids if questions[i]["answerable"]]
    unanswerable = [i for i in ids if not questions[i]["answerable"]]

    def group(field: str) -> dict:
        names = dict.fromkeys(questions[i][field] for i in ids)
        return {n: share([i for i in ids if questions[i][field] == n], right) for n in names}

    metrics = ("faithfulness", "answer_relevancy", "context_precision")
    return {
        "questions": len(ids),
        "correct": share(ids, right),
        "correct_when_answerable": share(answerable, right),
        "correct_not_found": share(unanswerable, right),
        "wrongly_not_found": share(answerable, lambda i: not rows[i]["found"]),
        "cites_every_expected_notice": share(answerable, cited),
        "notices_from_another_school": sum(row["other_school_notices"] for row in rows.values()),
        "answers_stopped_by_quote_check": sum(r["reason"] == "bad_quote" for r in rows.values()),
        "by_kind": group("kind"),
        "by_language": group("language"),
        "ragas": {
            name: {
                "mean": mean([row.get(name) for row in judged.values()]),
                "questions": sum(row.get(name) is not None for row in judged.values()),
            }
            for name in metrics
        }
        if judged
        else None,
        "latency_seconds": {
            "model": seconds([row["model_seconds"] for row in rows.values()]),
            "search_and_model": seconds(
                [
                    searched[i][mode]["seconds"] + rows[i]["model_seconds"]
                    for i in answerable
                    if i in searched
                ]
                or [0]
            ),
        },
        "failures": [
            {
                "id": i,
                **{k: questions[i][k] for k in ("kind", "school", "asker", "question")},
                "expected": questions[i]["answer"] or "not found",
                "expected_notices": questions[i]["notices"],
                "got": rows[i]["answer"],
                "reason": rows[i]["reason"],
                "sources": rows[i]["sources"],
                "notices_given": [text.split("\n", 1)[0] for text in rows[i]["contexts"]],
            }
            for i in ids
            if not rows[i]["correct"]
        ],
    }


def development_runs() -> list[dict]:
    """Every answer run on the development questions, so the tuning is visible."""
    count = len(load_questions("dev"))
    runs = []
    for path in sorted(PROGRESS.glob("answers-dev-*.jsonl"), key=lambda p: p.stat().st_ctime):
        rows = read(path)
        if len(rows) == count:
            correct = sum(row["correct"] for row in rows.values())
            runs.append({"setup": path.stem[-12:], "correct": correct, "of": count})
    return runs


def report(mode: str) -> None:
    for split in ("dev", "test"):
        count = len(load_questions(split))
        if len(read(progress("answers", split, mode))) < count:
            sys.exit(f"The {split} answers are not finished.")
    chosen = json.loads(SAMPLE.read_text(encoding="utf-8"))
    if len(read(progress("judge", "test", mode))) < len(chosen["ids"]):
        sys.exit("The test judge step is not finished.")
    check = json.loads(JUDGE_CHECK.read_text(encoding="utf-8"))
    content = {
        "what": "Answers from fictional school notices. Development questions were used to choose "
        "the setup; the test questions were used once, with the final setup.",
        "source": source(f"report --mode {mode}"),
        "answer_model": get_settings().answer_model,
        "judge_model": JUDGE,
        "judge_check": {key: check[key] for key in ("rule", "clearly_lower", "of", "passed")},
        "judge_sample": {
            "size": len(chosen["ids"]),
            **{key: chosen[key] for key in ("chosen_from", "seed", "ids")},
        },
        "setup": setup(mode) | {"fingerprint": fingerprint(mode)},
        "notes": [
            "correct: checked by code against expected facts, not by an AI.",
            "Ragas scores cover only the judge sample, not all test questions. Relevancy uses "
            "strictness 1.",
            f"Answers ran {WORKERS} at a time; search was timed alone, one question at a time.",
            "search_and_model covers only questions that have an answer; model covers all.",
            "Provider errors were retried and are never counted as a result.",
        ],
        "test": {
            "retrieval": retrieval_scores("test", mode),
            "answers": answer_scores("test", mode),
            "marking_review": json.loads(MARKING.read_text(encoding="utf-8"))
            if MARKING.exists()
            else [],
        },
        "development": {
            "retrieval": retrieval_scores("dev", mode),
            "answers": answer_scores("dev", mode),
            "runs": development_runs(),
        },
    }
    write(RESULT, content)


def main() -> None:
    parser = argparse.ArgumentParser(formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument(
        "step", choices=["retrieval", "answers", "check-judge", "sample", "judge", "report"]
    )
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--mode", choices=MODES, default=get_settings().search_mode)
    args = parser.parse_args()
    if args.step == "sample":
        sample()
        return
    if args.step in ("report", "check-judge"):
        {"report": report, "check-judge": check_judge}[args.step](args.mode)
        return
    if args.split == "test":
        allow_test(args.mode)
    {"retrieval": retrieval, "answers": answers, "judge": judge}[args.step](args.split, args.mode)


if __name__ == "__main__":
    main()
