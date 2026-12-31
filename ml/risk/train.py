"""Compare models and cutoff days, then train the chosen one. Never reads the test outcomes.

    python -m risk.train

Writes ml/artifacts/risk-<version>/ and results/risk_validation.json. Every run is in MLflow.
"""

import os
import time
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")

import mlflow
import numpy as np
import pandas as pd
import xgboost
from mlflow import MlflowClient
from mlflow.entities import Metric, Param
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

from risk import config
from risk.data import load
from risk.features import FEATURES, build
from risk.leakage import leaked_features
from risk.metrics import (
    at_threshold,
    calibration,
    provenance,
    ranking,
    threshold_for_recall,
    write_json,
)
from risk.models import ORDER, make, search_space

COMMAND = "python -m risk.train"


def dataset(tables, outcomes: pd.DataFrame, cutoff: int) -> tuple[pd.DataFrame, dict]:
    """Features with y (1 = Fail or Withdrawn), and a count of who was left out."""
    rows = build(tables, cutoff).merge(outcomes, on=config.KEYS, validate="one_to_one")
    dates = tables.registrations[[*config.KEYS, "date_unregistration"]]
    rows = rows.merge(dates, on=config.KEYS, validate="one_to_one")
    unclear = (rows["final_result"] == "Withdrawn") & rows["date_unregistration"].isna()
    kept = rows[~unclear].drop(columns="date_unregistration").reset_index(drop=True)
    kept["y"] = kept["final_result"].isin(["Fail", "Withdrawn"]).astype(int)
    return kept, {
        "enrolments": len(outcomes),
        "left_or_not_joined_by_cutoff": len(outcomes) - len(rows),
        "withdrawn_without_a_date": int(unclear.sum()),
        "used": len(kept),
        "at_risk_rate": round(float(kept["y"].mean()), 4),
    }


def folds(data: pd.DataFrame) -> list[tuple[np.ndarray, np.ndarray]]:
    """Split by student, so nobody is in both training and validation."""
    splitter = StratifiedGroupKFold(config.FOLDS, shuffle=True, random_state=config.SEED)
    return list(splitter.split(data, data["y"], data["id_student"]))


def out_of_fold(data: pd.DataFrame, splits, kind: str, params: dict) -> np.ndarray:
    """Each student is scored by a model that never saw that student."""
    x, y, scores = data[list(FEATURES)], data["y"], np.zeros(len(data))
    for train, valid in splits:
        model = make(kind, params).fit(x.iloc[train], y.iloc[train])
        scores[valid] = model.predict_proba(x.iloc[valid])[:, 1]
    return scores


def choose_cutoff(best_auc: dict[int, float]) -> int:
    good = [day for day, auc in best_auc.items() if auc >= config.GOOD_ENOUGH_AUC]
    return min(good) if good else max(best_auc, key=best_auc.get)


def choose_kind(auc: dict[str, float]) -> str:
    best = max(auc.values())
    return next(kind for kind in ORDER if auc[kind] >= best - config.SIMPLER_MARGIN)


def compare(datasets: dict[int, pd.DataFrame]) -> list[dict]:
    """Every model setting on every cutoff day, scored on validation folds only."""
    splits = {day: folds(data) for day, data in datasets.items()}
    jobs = [(day, kind, p) for day in datasets for kind in ORDER for p in search_space(kind)]

    def run(job) -> dict:
        day, kind, params = job
        data = datasets[day]
        scores = out_of_fold(data, splits[day], kind, params)
        per_fold = [roc_auc_score(data["y"].iloc[v], scores[v]) for _, v in splits[day]]
        return {
            "cutoff": day,
            "kind": kind,
            "params": params,
            "auc": float(np.mean(per_fold)),
            "auc_sd": float(np.std(per_fold)),
            "scores": scores,
        }

    with ThreadPoolExecutor(max_workers=12) as pool:
        return list(pool.map(run, jobs))


def log_runs(runs: list[dict], datasets: dict[int, pd.DataFrame]) -> None:
    mlflow.set_tracking_uri(f"sqlite:///{(config.ROOT / 'mlflow.db').as_posix()}")
    experiment = mlflow.set_experiment(f"risk-{config.VERSION}").experiment_id
    client = MlflowClient()
    for run in runs:
        name = f"{run['kind']}-day{run['cutoff']}"
        settings = {"model": run["kind"], "cutoff": run["cutoff"], **run["params"]}
        scores = {
            "val_roc_auc": run["auc"],
            "val_roc_auc_sd": run["auc_sd"],
            "val_pr_auc": ranking(datasets[run["cutoff"]]["y"], run["scores"])["pr_auc"],
        }
        now = int(time.time() * 1000)
        run_id = client.create_run(experiment, run_name=name).info.run_id
        client.log_batch(
            run_id,
            metrics=[Metric(key, value, now, 0) for key, value in scores.items()],
            params=[Param(key, str(value)) for key, value in settings.items()],
        )
        client.set_terminated(run_id)


def main() -> None:
    tables, outcomes = load(test=False)
    datasets, counts = {}, {}
    for day in config.CUTOFFS:
        leaks = leaked_features(build, tables, day)
        if leaks:
            raise SystemExit(f"Leak found on day {day}: {leaks}")
        datasets[day], counts[day] = dataset(tables, outcomes, day)
    runs = compare(datasets)
    log_runs(runs, datasets)

    best = {}
    for run in runs:
        key = (run["cutoff"], run["kind"])
        if key not in best or run["auc"] > best[key]["auc"]:
            best[key] = run
    auc = {day: {kind: best[day, kind]["auc"] for kind in ORDER} for day in config.CUTOFFS}
    if max(max(values.values()) for values in auc.values()) > config.SUSPICIOUS_AUC:
        raise SystemExit("ROC-AUC is above 0.95. Look for leakage before going on.")
    cutoff = choose_cutoff({day: max(values.values()) for day, values in auc.items()})
    rule_pick, kind = choose_kind(auc[cutoff]), config.OWNER_CHOICE
    chosen, data = best[cutoff, kind], datasets[cutoff]
    threshold = threshold_for_recall(data["y"], chosen["scores"], config.TARGET_RECALL)

    model = make(kind, chosen["params"]).fit(data[list(FEATURES)], data["y"])
    config.ARTIFACT.mkdir(parents=True, exist_ok=True)
    model.get_booster().save_model(config.ARTIFACT / "model.json")
    source = provenance(COMMAND)
    write_json(
        config.ARTIFACT / "meta.json",
        {
            "version": config.VERSION,
            "kind": kind,
            "cutoff_day": cutoff,
            "threshold": threshold,
            "features": list(FEATURES),
            "target": "Fail or Withdrawn, against Pass or Distinction",
            "trained_on": "OULAD, all presentations before 2014J",
            "training_rows": len(data),
            "params": chosen["params"],
            "xgboost": xgboost.__version__,
            "source": source,
        },
    )
    write_json(
        config.RESULTS / "risk_validation.json",
        {
            "what": "Validation only: 5 folds split by student, presentations before 2014J",
            "source": source,
            "leakage_check": "passed: changing data after each cutoff changed no feature",
            "rows": {str(day): counts[day] for day in config.CUTOFFS},
            "comparison": [
                {
                    "cutoff_day": day,
                    "model": kind_,
                    "roc_auc": round(best[day, kind_]["auc"], 4),
                    "roc_auc_fold_sd": round(best[day, kind_]["auc_sd"], 4),
                    "pr_auc": ranking(datasets[day]["y"], best[day, kind_]["scores"])["pr_auc"],
                    "params": best[day, kind_]["params"],
                }
                for day in config.CUTOFFS
                for kind_ in ORDER
            ],
            "runs_logged_in_mlflow": len(runs),
            "chosen": {
                "model": kind,
                "cutoff_day": cutoff,
                "why_this_day": f"earliest day with ROC-AUC of {config.GOOD_ENOUGH_AUC} or more",
                "planned_rule": f"simplest model within {config.SIMPLER_MARGIN} of the best",
                "planned_rule_picked": rule_pick,
                "why_this_model": "chosen by the project owner before any test outcome was read",
                "at_threshold": at_threshold(data["y"], chosen["scores"], threshold),
                "calibration": calibration(data["y"], chosen["scores"]),
            },
        },
    )
    print(pd.DataFrame(auc).T.round(4).to_string())
    print(f"Chosen: {kind}, day {cutoff}, threshold {threshold:.3f}")


if __name__ == "__main__":
    main()
