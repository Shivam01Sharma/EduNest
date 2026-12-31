"""Read the search benchmark in evals/search/ and compare its parts for duplicates.

Each part is one text file with its own topics:

    ## Topic
    F: who | date              names of the facts
    T: Camp for {who}          title of every notice of the topic
    B: The camp is on {date}.  body of every notice
    1: class 5 | 14 July       facts of notice 1
    1e: ...                    an English question that only notice 1 answers
    1h: ...                    the same in Hinglish
    *h: {who} ka camp kab hai? one Hinglish question for each notice (training only)

Notices of one topic share their wording and differ only in facts, so search has to be exact.

    python -m search.benchmark     # sizes and closest pairs
"""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "evals" / "search"
PARTS = ("train", "validation", "test")
LANGUAGES = {"e": "english", "h": "hinglish"}
MAX_BODY = 500  # one part in the app's index, so one notice is one vector
# Cosine similarity of character groups. Above this, two texts count as near duplicates.
NEAR_DUPLICATE = 0.8


@dataclass(frozen=True)
class Notice:
    id: str
    topic: str
    title: str
    body: str

    @property
    def text(self) -> str:
        """The same text the app embeds: title, then content."""
        return f"{self.title}\n{self.body}"


@dataclass(frozen=True)
class Question:
    id: str
    topic: str
    language: str
    text: str
    notice: str


@dataclass(frozen=True)
class Part:
    notices: tuple[Notice, ...]
    questions: tuple[Question, ...]

    @property
    def topics(self) -> list[str]:
        return list(dict.fromkeys(notice.topic for notice in self.notices))


def _topic(part: str, number: int, name: str, lines: list[str]) -> tuple[list, list]:
    fields: list[str] = []
    title = body = ""
    facts: dict[str, dict[str, str]] = {}
    asked: list[tuple[str, str, str]] = []
    for line in lines:
        key, _, value = line.partition(": ")
        if key == "F":
            fields = value.split(" | ")
        elif key == "T":
            title = value
        elif key == "B":
            body = value
        elif key.isdigit():
            facts[key] = dict(zip(fields, value.split(" | "), strict=True))
        elif re.fullmatch(r"[\d*][eh]", key):
            keys = facts if key[0] == "*" else [key[0]]
            asked += [(k, key[1], value.format(**facts[k])) for k in keys]
        else:
            raise ValueError(f"{part}, {name}: cannot read {line!r}")
    prefix = f"{part}-{number:02d}"

    def sentence(text: str, values: dict[str, str]) -> str:
        text = text.format(**values)
        # A fact at the start of a sentence needs a capital letter.
        return re.sub(r"(^|[.!?] )([a-z])", lambda m: m[1] + m[2].upper(), text)

    notices = [
        Notice(f"{prefix}-{key}", name, sentence(title, values), sentence(body, values))
        for key, values in facts.items()
    ]
    questions = [
        Question(f"{prefix}-q{i:02d}", name, LANGUAGES[language], text, f"{prefix}-{key}")
        for i, (key, language, text) in enumerate(asked, 1)
    ]
    return notices, questions


def load(part: str) -> Part:
    text = (FOLDER / f"{part}.txt").read_text(encoding="utf-8")
    notices, questions = [], []
    for number, block in enumerate(re.split(r"^## ", text, flags=re.MULTILINE)[1:], 1):
        name, *lines = [line.strip() for line in block.splitlines() if line.strip()]
        new_notices, new_questions = _topic(part, number, name, lines)
        notices += new_notices
        questions += new_questions
    return Part(tuple(notices), tuple(questions))


def sha256(part: str) -> str:
    """Line endings do not count, so Windows, Linux and Git agree."""
    data = (FOLDER / f"{part}.txt").read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def used_questions() -> list[str]:
    """The 150 questions of the notice answers phase. Their results are known."""
    lines = (ROOT / "evals" / "questions.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line)["question"] for line in lines if line]


def normal(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


def closest(first: list[str], second: list[str], count: int = 5) -> list[tuple[float, str, str]]:
    """The most similar pairs between two lists. An exact copy has similarity 1."""
    counter = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), preprocessor=normal)
    counter.fit([*first, *second])
    scores = (counter.transform(first) @ counter.transform(second).T).toarray()
    best = np.argsort(-scores, axis=None)[:count]
    return [
        (round(float(scores[i, j]), 3), first[i], second[j])
        for i, j in zip(*np.unravel_index(best, scores.shape), strict=True)
    ]


def comparisons() -> dict[str, tuple[list[str], list[str]]]:
    parts = {name: load(name) for name in PARTS}
    pairs = {}
    for a, b in (("train", "validation"), ("train", "test"), ("validation", "test")):
        pairs[f"questions: {a} and {b}"] = tuple(
            [q.text for q in parts[name].questions] for name in (a, b)
        )
        pairs[f"notices: {a} and {b}"] = tuple(
            [n.text for n in parts[name].notices] for name in (a, b)
        )
    for name in PARTS:
        pairs[f"questions: {name} and evals/questions.jsonl"] = (
            [q.text for q in parts[name].questions],
            used_questions(),
        )
    return pairs


def main() -> None:
    for name in PARTS:
        part = load(name)
        hinglish = sum(q.language == "hinglish" for q in part.questions)
        print(
            f"{name}: {len(part.topics)} topics, {len(part.notices)} notices, "
            f"{len(part.questions)} questions, {hinglish / len(part.questions):.0%} Hinglish"
        )
    for name, (first, second) in comparisons().items():
        print(f"\n{name}")
        for score, a, b in closest(first, second, 3):
            print(f"  {score:.3f}  {a[:90]!r}  {b[:90]!r}")


if __name__ == "__main__":
    main()
