"""Score the saved model once on the latest presentation (2014J).

    python -m risk.evaluate

Refuses to run a second time for the same model version. Writes results/risk_model.json and
plots in results/risk_model/.
"""

import json
from datetime import date

import numpy as np
import pandas as pd
import shap
import xgboost

from risk import config, plots
from risk.data import load
from risk.features import build
from risk.leakage import leaked_features
from risk.metrics import (
    at_threshold,
    bootstrap_ci,
    by_group,
    calibration,
    provenance,
    ranking,
    write_json,
)
from risk.train import dataset

COMMAND = "python -m risk.evaluate"
RESULT = config.RESULTS / "risk_model.json"


def refuse_second_test(version: str) -> None:
    if RESULT.exists():
        done = json.loads(RESULT.read_text(encoding="utf-8"))["model_version"]
        if done == version:
            raise SystemExit(f"Model {version} was already tested. A new test needs a new version.")


def main() -> None:
    meta = json.loads((config.ARTIFACT / "meta.json").read_text(encoding="utf-8"))
    refuse_second_test(meta["version"])
    source = provenance(COMMAND)
    if source["uncommitted_code"]:
        raise SystemExit("Commit the code first, so the result names the code that made it.")
    booster = xgboost.Booster(model_file=config.ARTIFACT / "model.json")
    cutoff, threshold = meta["cutoff_day"], meta["threshold"]

    tables, outcomes = load(test=True)
    leaks = leaked_features(build, tables, cutoff)
    if leaks:
        raise SystemExit(f"Leak found: {leaks}")
    data, counts = dataset(tables, outcomes, cutoff)
    x = data[meta["features"]]
    data["p"] = booster.predict(xgboost.DMatrix(x))
    y, p = data["y"], data["p"]

    _, earlier = load(test=False)
    known = data["id_student"].isin(earlier["id_student"])
    new = data[~known]
    scores = ranking(y, p)
    shap_values = shap.TreeExplainer(booster).shap_values(x)
    importance = pd.Series(np.abs(shap_values).mean(axis=0), index=meta["features"])
    groups = by_group(data, config.PROTECTED, threshold)
    fit = calibration(y, p)
    write_json(
        RESULT,
        {
            "what": f"One test on OULAD presentation {config.TEST_PRESENTATION}",
            "model_version": meta["version"],
            "source": source,
            "tested_on": date.today().isoformat(),
            "cutoff_day": cutoff,
            "rows": counts,
            **scores,
            "confidence_95": bootstrap_ci(y, p, data["id_student"]),
            "suspicious": scores["roc_auc"] > config.SUSPICIOUS_AUC,
            "at_threshold": at_threshold(y, p, threshold),
            "calibration": fit,
            "students_also_in_earlier_data": {
                "rows": int(known.sum()),
                "students": int(data.loc[known, "id_student"].nunique()),
                "without_them": {
                    "rows": len(new),
                    **ranking(new["y"], new["p"]),
                    "at_threshold": at_threshold(new["y"], new["p"], threshold),
                },
            },
            "by_course": by_group(data, ["code_module"], threshold)["code_module"],
            "group_differences": groups,
            "shap_mean_absolute": importance.sort_values(ascending=False).round(4).to_dict(),
        },
    )
    plots.save_all(config.RESULTS / "risk_model", y, p, scores, fit, importance, groups)
    print(json.dumps(scores))


if __name__ == "__main__":
    main()
