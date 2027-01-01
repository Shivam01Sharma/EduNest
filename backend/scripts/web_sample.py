"""Copy a few saved assistant answers into the website's sample, unchanged.

    python -m scripts.web_sample

The answers come from the one final test run of the assistant. Nothing is asked again here. The
notice text comes from the demo data, and every quote is checked against it.
"""

import json

from app.config import ROOT
from app.seed import CLASSES, SCHOOLS, notices_for

CASES = {"t28": "Two routes", "t55": "Hinglish", "t26": "Risk", "t48": "A parent asks about risk"}
RUN = ROOT / "evals" / "agent_test_run.json"
RESULT = ROOT / "results" / "agent.json"
TARGET = ROOT / "web" / "content" / "samples.json"


def read(path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def notice(school: dict, source: dict) -> dict:
    places = {f"{grade}-{section}": n for n, (grade, section) in enumerate(CLASSES)}
    rows, _ = notices_for(school, places)
    body = next(row["body"] for row in rows if row["title"] == source["title"])
    if body[source["start"] : source["end"]] != source["quote"]:
        raise SystemExit(f"The quote is not in the notice: {source['title']}")
    return {"id": source["notice_id"], "title": source["title"], "body": body}


def main() -> None:
    lines = (ROOT / "evals" / "agent_cases.jsonl").read_text(encoding="utf-8").splitlines()
    cases = {case["id"]: case for case in map(json.loads, lines)}
    saved = {}
    for path in (ROOT / "evals" / "progress").glob("agent-test-*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            saved[row["id"]] = row
    samples = []
    for name, label in CASES.items():
        row, case = saved[f"{name}#1"], cases[name]
        school = next(s for s in SCHOOLS if s["slug"] == case["school"])
        samples.append(
            {
                "id": name,
                "label": label,
                "school": school["name"],
                "asker": case["asker"].rstrip("0123456789"),
                "notices": [notice(school, source) for source in row["sources"]],
                **{key: row[key] for key in ("question", "routes", "outcome", "answer")},
                **{key: row[key] for key in ("tools", "sources")},
            }
        )
    run, test = read(RUN), read(RESULT)["test"]
    content = {
        "source": {
            "run_started": run["started"],
            "commit": run["commit"],
            "model": run["setup"]["model"],
            "command": "python -m scripts.web_sample",
        },
        "test": test["task_success"],
        "samples": samples,
    }
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(samples)} saved answers written to {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
