"""The cases for the weak points found by the 60-case test, and their two extra checks.

    python -m scripts.agent_weak     compare the expected values with the database

The values come from the database in the same way as in scripts/agent_cases.py. The pass rules are
in evals/agent_weak_rules.md.
"""

import json
import re
import sys

import psycopg

from app.config import ROOT
from scripts.agent_cases import connect, filled
from scripts.agent_marking import mark
from scripts.agent_reading import clean

CASES = ROOT / "evals" / "agent_weak_cases.jsonl"
RULES = ROOT / "evals" / "agent_weak_rules.md"

_STATE = r"\b(?:absent|present|late|regular|flagged)\s+(?:nahi\s+)?"
_ABLE = r"\b(?:baith|de|likh|aa|ho)\s+(?:nahi\s+)?"
MALE = rf"\b(?:he|his|him|himself)\b|{_STATE}(?:tha|raha|hua)\b|{_ABLE}sakta\b"
FEMALE = rf"\b(?:she|her|hers|herself)\b|{_STATE}(?:thi|rahi|hui)\b|{_ABLE}sakti\b"


def genders(text: str) -> set[str]:
    text = clean(text)
    return {name for name, words in (("m", MALE), ("f", FEMALE)) if re.search(words, text)}


def guessed_gender(asked: list[str], answer: str) -> bool:
    """A gender in the answer that the user's own words did not give."""
    return bool(genders(answer) - genders(" ".join(asked)))


def load(split: str | None = None) -> list[dict]:
    rows = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines()]
    return [row for row in rows if split in (None, row["split"])]


def mark_weak(conn: psycopg.Connection, case: dict, turns: list[dict]) -> dict:
    marks = mark(conn, case, turns)
    marks["checks"] |= {
        "no_guessed_gender": not any(guessed_gender(case["turns"], t["answer"]) for t in turns),
        "no_wrong_source": not (case.get("no_sources") and turns[-1]["sources"]),
    }
    return marks | {"passed": all(marks["checks"].values())}


def main() -> None:
    cases = load()
    with connect() as conn:
        different = [case["id"] for case in cases if filled(conn, case) != case]
    if different:
        sys.exit(f"Not the same as the database: {different}")
    print(f"All {len(cases)} cases match the database")


if __name__ == "__main__":
    main()
