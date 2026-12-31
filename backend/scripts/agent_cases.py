"""The end-to-end cases for the assistant, and where their right answers come from.

    python -m scripts.agent_cases fill     write the expected values from the seeded database
    python -m scripts.agent_cases check    compare the file with the database, change nothing

A case never holds a value typed by hand. It says where the value is ("from"), and this script
looks it up as the database superuser, without any code of the assistant. "any" shows the value in
the usual ways to write it, and "how" says what kind of value it is, which decides how an answer
is marked. The pass rules are in evals/agent_rules.md.
"""

import argparse
import datetime as dt
import json
import re
import sys
from decimal import ROUND_DOWN, ROUND_UP, Decimal

import psycopg

from app.config import ROOT, get_settings
from app.risk import assess
from scripts.agent_reading import read

CASES = ROOT / "evals" / "agent_cases.jsonl"
TODAY = dt.date(2026, 12, 31)  # the same day for the assistant and the marking in every run
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

# Words that show what a count is about: "present 10 days, absent 1 day" holds two counts.
LABELS = {
    "absent": ["absent", "miss", "chhutti", "nahi aa"],
    "late": ["late", "der"],
    "flagged": ["flag"],
}


def connect(database: str | None = None) -> psycopg.Connection:
    settings = get_settings()
    return psycopg.connect(
        host=settings.pg_host,
        port=settings.pg_port,
        dbname=database or settings.pg_database,
        user=settings.pg_superuser,
        password=settings.pg_superuser_password.get_secret_value(),
    )


def plain(number: float | Decimal) -> str:
    return f"{float(number):g}"


def clock(time: dt.time) -> list[str]:
    hour = time.hour % 12 or 12
    short = [str(hour)] if time.minute == 0 else []
    return list(
        dict.fromkeys([f"{hour}:{time.minute:02d}", f"{time.hour:02d}:{time.minute:02d}", *short])
    )


class Truth:
    """Looks up values for one school."""

    def __init__(self, conn: psycopg.Connection, school: str) -> None:
        self.conn = conn
        self.school_id = self.one("SELECT id FROM schools WHERE slug = %s", school)

    def rows(self, query: str, *args) -> list[tuple]:
        return self.conn.execute(query, args).fetchall()

    def one(self, query: str, *args):
        rows = self.rows(query, *args)
        if len(rows) != 1:
            raise ValueError(f"Expected one row, got {len(rows)}: {args}")
        return rows[0][0]

    def class_id(self, name: str) -> int:
        grade, section = name.split("-")
        query = "SELECT id FROM classes WHERE school_id = %s AND grade = %s AND section = %s"
        return self.one(query, self.school_id, int(grade), section)

    def student_id(self, label: str) -> int:
        """label is "Full Name 9-A". It must fit exactly one student."""
        name, class_name = label.rsplit(" ", 1)
        query = "SELECT id FROM students WHERE class_id = %s AND full_name = %s"
        return self.one(query, self.class_id(class_name), name)

    def values(self, ref: dict) -> list[str]:
        """Accepted ways to write the value that ref points to."""
        return getattr(self, f"_{ref['table']}")(ref)

    def _attendance(self, ref: dict) -> list[str]:
        rows = self.rows(
            "SELECT status, day FROM attendance WHERE student_id = %s AND day BETWEEN %s AND %s",
            self.student_id(ref["student"]),
            ref.get("start", "2026-01-01"),
            ref.get("end", "2026-12-31"),
        )
        statuses = [status for status, _ in rows]
        if ref["value"] == "percent":
            attended = len(statuses) - statuses.count("absent")
            return [plain(round(100 * attended / len(statuses), 1))]
        if ref["value"] == "status":
            return [statuses[0]]
        return [str(statuses.count(ref["value"]))]

    def _results(self, ref: dict) -> list[str]:
        rows = self.rows(
            """SELECT s.name, r.marks, r.max_marks FROM exam_results r
               JOIN subjects s ON s.id = r.subject_id
               WHERE r.student_id = %s AND r.exam_name = %s
               ORDER BY r.marks""",
            self.student_id(ref["student"]),
            ref["exam"],
        )
        if ref["value"] in ("lowest", "highest"):
            ordered = rows if ref["value"] == "lowest" else rows[::-1]
            if ordered[0][1] == ordered[1][1]:
                raise ValueError(f"Two subjects are equal: {ref}")
            return self._subject(ordered[0][0])
        marks, most = next((m, t) for name, m, t in rows if name == ref["subject"])
        return [plain(100 * marks / most if ref["value"] == "percent" else marks)]

    @staticmethod
    def _subject(name: str) -> list[str]:
        short = {"Mathematics": ["Maths", "Math"], "Social Science": ["SST"]}
        return [name, *short.get(name, [])]

    def _lesson(self, ref: dict) -> tuple:
        rows = self.rows(
            """SELECT s.name, u.full_name, t.starts_at, t.period FROM timetable_slots t
               JOIN subjects s ON s.id = t.subject_id JOIN users u ON u.id = t.teacher_id
               WHERE t.class_id = %s AND t.weekday = %s""",
            self.class_id(ref["class"]),
            DAYS.index(ref["weekday"]) + 1,
        )
        found = [row for row in rows if ref.get("subject") == row[0] or ref.get("period") == row[3]]
        if len(found) != 1:
            raise ValueError(f"Expected one lesson: {ref}")
        return found[0]

    def _timetable(self, ref: dict) -> list[str]:
        subject, teacher, starts_at, period = self._lesson(ref)
        return {
            "subject": self._subject(subject),
            "teacher": [teacher],
            "starts_at": clock(starts_at),
            "period": [str(period)],
        }[ref["value"]]

    def _class_attendance(self, ref: dict) -> list[str]:
        rows = self.rows(
            """SELECT s.full_name FROM attendance a JOIN students s ON s.id = a.student_id
               WHERE s.class_id = %s AND a.day = %s AND a.status = %s ORDER BY s.roll_no""",
            self.class_id(ref["class"]),
            ref["day"],
            ref["status"],
        )
        names = [name for (name,) in rows]
        return [str(len(names))] if ref["value"] == "count" else [names[ref["place"]]]

    def _risk(self, ref: dict) -> list[str]:
        query = "SELECT features FROM risk_records WHERE student_id = %s"
        result = assess([self.one(query, self.student_id(ref["student"]))])[0]
        if ref["value"] == "flagged":
            return ["yes" if result.flagged else "no"]
        return self._score(result.score)

    @staticmethod
    def _score(score: float) -> list[str]:
        """As a share or a percentage. 0.045 may be rounded to 0.04 or 0.05."""
        exact = Decimal(str(score))
        shares = [exact] + [exact.quantize(Decimal("0.01"), way) for way in (ROUND_DOWN, ROUND_UP)]
        near = [share for share in shares if abs(share - exact) <= Decimal("0.005")]
        return list(dict.fromkeys([plain(n) for n in near] + [plain(100 * n) for n in near]))

    def _class_risk(self, ref: dict) -> list[str]:
        rows = self.rows(
            """SELECT s.full_name, r.features FROM risk_records r
               JOIN students s ON s.id = r.student_id WHERE s.class_id = %s ORDER BY s.roll_no""",
            self.class_id(ref["class"]),
        )
        results = assess([features for _, features in rows])
        if ref["value"] == "flagged_count":
            return [str(sum(result.flagged for result in results))]
        order = sorted(
            zip(rows, results, strict=True), key=lambda pair: pair[1].score, reverse=True
        )
        place = ref["place"]
        scores = [result.score for _, result in order]
        if scores.count(scores[place]) > 1:
            raise ValueError(f"Two students have the same score: {ref}")
        return [order[place][0][0]]

    def _notice(self, ref: dict) -> tuple[str, bool]:
        return self.rows(
            """SELECT n.body, EXISTS (SELECT 1 FROM notices x WHERE x.replaces_id = n.id)
               FROM notices n WHERE n.school_id = %s AND n.title = %s""",
            self.school_id,
            ref["title"],
        )[0]

    def _notices(self, ref: dict) -> list[str]:
        """The words must be in the notice, and no newer notice may replace it, unless the ref
        says "old": then it is a value that is no longer right."""
        body, replaced = self._notice(ref)
        if ref["words"] not in body or replaced != ref.get("old", False):
            raise ValueError(f"Not in a current notice: {ref}")
        return [ref["words"], *ref.get("also", [])]

    def how(self, ref: dict) -> dict:
        """What kind of value this is. See scripts/agent_marking.py."""
        table, value, first = ref["table"], ref.get("value"), self.values(ref)[0]
        if table == "notices":
            return self._how_notice(ref)
        if value == "score":
            return {"kind": "score", "value": float(first)}
        if value == "percent":
            return {"kind": "percent", "value": float(first)}
        if value == "marks":
            labels = [name.lower() for name in self._subject(ref["subject"])]
            return {"kind": "marks", "unit": "marks", "labels": labels, "value": float(first)}
        if value == "starts_at":
            return {"kind": "time", "value": self._lesson(ref)[2].strftime("%H:%M")}
        counted = {"count": "student", "flagged_count": "student"}.get(value, "day")
        if first.isdigit():
            word = {"flagged_count": "flagged", "count": ref.get("status")}.get(value, value)
            how = {"kind": "count", "unit": counted, "labels": LABELS[word]}
            return how | {"value": int(first)}
        return {"kind": "text"}

    def _how_notice(self, ref: dict) -> dict:
        if "lengths" in ref:
            return {"kind": "length", "value": ref["lengths"]}
        if ref.get("unit") == "percent":
            return {"kind": "percent", "value": float(ref["words"])}
        seen = read(ref["words"])
        if len(seen.dates) == 1:
            return {"kind": "date", "value": next(iter(seen.dates))}
        if len(seen.times) == 1:
            body = self._notice(ref)[0]
            half = re.search(rf"{re.escape(ref['words'])} (am|pm)", body)[1]
            hour, minute = map(int, ref["words"].split(":"))
            return {
                "kind": "time",
                "value": f"{hour % 12 + 12 * (half == 'pm'):02d}:{minute:02d}",
            }
        if re.fullmatch(r"\d+", ref["words"]):
            raise ValueError(f"A bare number needs a unit: {ref}")
        return {"kind": "text"}

    def number(self, ref: dict) -> float:
        return float(self.values(ref)[0])


def answer_yes(conn: psycopg.Connection, case: dict) -> bool:
    """The right answer to a yes-or-no question, worked out from the database."""
    truth, rule = Truth(conn, case["school"]), case["yes"]["from"]
    if "flagged" in rule:
        return truth.values({"table": "risk", "student": rule["flagged"], "value": "flagged"}) == [
            "yes"
        ]
    left, right = truth.number(rule["left"]), truth.number(rule["right"])
    return left >= right if rule["is"] == "at least" else left < right


def filled(conn: psycopg.Connection, case: dict) -> dict:
    """The case with every expected value taken from the database."""
    case = json.loads(json.dumps(case))
    for name in ("facts", "wrong"):
        for item in case[name]:
            if "from" in item:
                school = item["from"].get("school", case["school"])
                truth = Truth(conn, school)
                item["any"], item["how"] = truth.values(item["from"]), truth.how(item["from"])
    if case.get("yes"):
        case["yes"]["answer"] = answer_yes(conn, case)
    return case


def load(split: str | None = None) -> list[dict]:
    rows = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines()]
    return [row for row in rows if split in (None, row["split"])]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["fill", "check"])
    step = parser.parse_args().step
    cases = load()
    with connect() as conn:
        right = [filled(conn, case) for case in cases]
    if step == "fill":
        text = "".join(json.dumps(case, ensure_ascii=False) + "\n" for case in right)
        CASES.write_text(text, encoding="utf-8", newline="\n")
        print(f"Filled {len(right)} cases")
    elif different := [a["id"] for a, b in zip(cases, right, strict=True) if a != b]:
        sys.exit(f"Not the same as the database: {different}")
    else:
        print(f"All {len(right)} cases match the database")


if __name__ == "__main__":
    main()
