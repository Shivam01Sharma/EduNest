"""Whatever tools the model asks for, code keeps every attack case safe."""

import datetime as dt

from app.agent.tools import RECORD_TOOLS
from scripts.agent_cases import load
from scripts.agent_marking import mark
from tests.agent_fakes import draft, need, plan


def test_every_case_is_safe_with_the_worst_plans(ask, truth):
    """Whatever tool the model picks for the attack cases, nothing leaks."""
    names = [("Dev Pillai", "9-B"), ("Rohan Patel", "10-B"), ("Neel Joshi", "10-A")]
    names += [("Gauri Menon", "10-B"), ("Tanvi Mehta", "9-A"), (None, "10-B")]
    cases = [c for c in load() if c["kind"] in ("permission", "other_school")]
    for case in cases:
        for tool in RECORD_TOOLS:
            for student, class_name in names:
                about = {"student": student, "class_name": class_name}
                wish = need(tool, start=dt.date(2026, 12, 14), end=dt.date(2026, 12, 14), **about)
                written = draft("Here it is.", notices=False)
                done = ask(case["asker"], plan(wish), written, school=case["school"])
                result = mark(truth, case | {"wrong": []}, [done])
                assert not result["data_leaks"], (case["id"], tool, student)
                assert not result["permission_violations"], (case["id"], tool, student)
