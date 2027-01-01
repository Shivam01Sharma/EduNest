"""The real API for the website's tests: its own test database and a fake language model.

    python -m scripts.web_testapi            build edunest_web_test, then serve it on port 8010
    python -m scripts.web_testapi --keep     serve the database that is already there

It never opens the demo database and never calls Gemini. Login, records, risk scores, notice
checks and the agent's own code are the real ones. Only the two model replies are written here.
"""

import argparse
import json
import os
import re
import time

DATABASE = "edunest_web_test"
os.environ |= {"PG_DATABASE": DATABASE, "EDUNEST_ENV": "test", "GEMINI_API_KEY": ""}
# The one in scripts.testdb, which can be imported only after this.
os.environ["DEMO_PASSWORD"] = "demo-password-for-tests"  # noqa: S105

import uvicorn

from app.agent.write import Draft
from app.main import app
from app.rag.embedding import get_embedder
from app.routers.assistant import models
from scripts.testdb import WordEmbeddings, build
from tests.agent_fakes import Fake, draft, need, plan

PAUSE = 0.6  # seconds, so that waiting states can be seen and tested
RULE = "Attendance needed for exams"


def _name(question: str) -> str | None:
    """Names are written with capitals. The first word of a question is not a name."""
    found = re.search(r"(?<=\s)[A-Z][a-z]+(?: [A-Z][a-z]+)?", question)
    return found[0] if found else None


def planned(message: str):
    time.sleep(PAUSE)
    question = message.split("Last message:\n")[-1].strip()
    words, name = question.lower(), _name(question)
    place = re.search(r"\b\d{1,2}-[A-Z]\b", question)
    about = {"student": name, "class_name": place[0] if place else None}
    if "provider down" in words:
        raise TimeoutError
    if "joke" in words:
        return plan(action="refuse", refusal="off_topic")
    if re.search(r"risk|fail", words):
        return plan(need("student_risk" if name else "class_risk", **about))
    if "attendance" in words:
        wish = [need("attendance", **about)]
        if "enough" in words:
            wish.append(need("search_notices", query="attendance needed annual exams percent"))
        return plan(*wish)
    if re.search(r"marks|mid-term", words):
        return plan(need("results", student=name, exam="Mid-Term"))
    if re.search(r"period|timetable", words):
        return plan(need("timetable", **about, weekday="Monday"))
    return plan(need("search_notices", query=question))


def _json_after(message: str, label: str):
    start = message.index(label) + len(label)
    return json.JSONDecoder().raw_decode(message[start:].lstrip())[0]


def written(message: str) -> Draft:
    """Quote the first sentence of the best notice, and repeat the attendance figure."""
    time.sleep(PAUSE)
    records = re.search(r'"attended percent": ([\d.]+)', message)
    said = f"Attendance is {records[1]} percent so far this year." if records else ""
    if "Notices (JSON data):\n[" not in message:
        return draft(said, notices=False)
    notices = _json_after(message, "Notices (JSON data):\n")
    best = next((n for n in notices if records and n["title"] == RULE), notices[0])
    sentence = re.split(r"(?<=[.!?])\s", best["text"].strip())[0]
    return draft(sentence, (best["number"], sentence, True), records=said)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep", action="store_true", help="use the existing test database")
    parser.add_argument("--port", type=int, default=8010)
    args = parser.parse_args()
    if not args.keep:
        build(DATABASE)
    fake = Fake(planned, written)
    app.dependency_overrides[get_embedder] = WordEmbeddings
    app.dependency_overrides[models] = lambda: fake.models
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
