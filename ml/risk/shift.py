"""Explain the gap between validation and test. Describes the data only; changes no model.

    python -m risk.shift

Writes results/risk_shift.json: feature averages for each course and presentation.
"""

import json

import pandas as pd

from risk import config
from risk.data import load
from risk.metrics import provenance, write_json
from risk.train import dataset

COLUMNS = ["score_mean", "scores_known", "work_due", "work_missing", "work_late", "active_days"]


def main() -> None:
    cutoff = json.loads((config.ARTIFACT / "meta.json").read_text(encoding="utf-8"))["cutoff_day"]
    data = pd.concat(
        [dataset(*load(test=test), cutoff)[0] for test in (False, True)], ignore_index=True
    )
    groups = data.groupby(config.COURSE)
    table = groups[COLUMNS].mean().round(2)
    table["at_risk_rate"] = groups["y"].mean().round(4)
    table["rows"] = groups.size()
    write_json(
        config.RESULTS / "risk_shift.json",
        {
            "what": f"Feature averages on day {cutoff}; {config.TEST_PRESENTATION} is the test set",
            "source": provenance("python -m risk.shift"),
            "courses": table.reset_index().to_dict("records"),
        },
    )
    print(table.to_string())


if __name__ == "__main__":
    main()
