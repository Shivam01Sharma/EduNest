"""Make invented OULAD-style records for the demo schools.

    python -m risk.demo_records

Invents clicks and hand-ins, then runs the real feature code on them, so the records have the
same meaning as the model's features. Nothing here comes from OULAD or from a real student.
"""

import json
import math

import numpy as np
import pandas as pd

from risk import config
from risk.data import Tables
from risk.features import FEATURES, build
from risk.metrics import write_json

OUTPUT = config.ROOT / "backend" / "app" / "demo_risk_records.json"
SCHOOLS = 3
STUDENTS = 130  # a little more than the largest demo school
WORK = [("TMA", 20), ("TMA", 41)]


def invent(cutoff: int) -> tuple[Tables, pd.Series]:
    """Raw-style tables, and how engaged each invented student is."""
    rng = np.random.default_rng(config.SEED)
    registrations, daily, work, submissions, engagement = [], [], [], [], {}
    for school in range(SCHOOLS):
        course = (f"DEMO{school}", "demo")
        ids = [100 * school + n for n in range(len(WORK))]
        work += [(*course, i, kind, due) for i, (kind, due) in zip(ids, WORK, strict=True)]
        for n in range(STUDENTS):
            student, level = 1000 * school + n, rng.normal(0.9, 1)
            engagement[(course[0], student)] = level
            registrations.append((*course, student, -30.0, math.nan))
            fades = rng.random() < 0.12 - 0.08 * math.tanh(level)
            stops = rng.integers(15, cutoff) if fades else cutoff + 1
            chance = 1 / (1 + math.exp(-(0.9 * level)))
            for day in range(-10, stops):
                if rng.random() < chance:
                    clicks = int(rng.lognormal(2.7 + 0.25 * level, 0.8)) + 1
                    daily.append((*course, student, day, clicks))
            for i, (_, due) in zip(ids, WORK, strict=True):
                if due < stops and rng.random() < 1 / (1 + math.exp(-(2.8 + 1.4 * level))):
                    day = due - round(rng.normal(1.5 + level, 2.5))
                    score = round(min(100, max(10, rng.normal(72 + 9 * level, 9))))
                    submissions.append((i, student, day, 0, float(score)))
    keys = config.KEYS
    return Tables(
        pd.DataFrame(registrations, columns=[*keys, "date_registration", "date_unregistration"]),
        pd.DataFrame(daily, columns=[*keys, "date", "clicks"]),
        pd.DataFrame(work, columns=[*config.COURSE, "id_assessment", "kind", "due"]),
        pd.DataFrame(
            submissions, columns=["id_assessment", "id_student", "submitted", "banked", "score"]
        ),
    ), pd.Series(engagement)


def records(cutoff: int) -> dict:
    tables, engagement = invent(cutoff)
    rows = build(tables, cutoff)
    rows["level"] = [
        engagement[key] for key in zip(rows["code_module"], rows["id_student"], strict=True)
    ]
    schools = []
    for _, part in rows.groupby("code_module"):
        ordered = part.sort_values("level", ascending=False)[list(FEATURES)]
        schools.append(
            [
                {k: None if math.isnan(v) else round(v, 4) for k, v in row.items()}
                for row in ordered.to_dict("records")
            ]
        )
    return {
        "label": "Invented OULAD-style demo records. Not real students and not rows from OULAD.",
        "made_by": "ml/risk/demo_records.py",
        "cutoff_day": cutoff,
        "order": "most engaged student first",
        "schools": schools,
    }


def main() -> None:
    meta = json.loads((config.ARTIFACT / "meta.json").read_text(encoding="utf-8"))
    write_json(OUTPUT, records(meta["cutoff_day"]))
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
