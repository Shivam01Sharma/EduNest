"""The three candidates: a simple rule, logistic regression and XGBoost."""

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from xgboost import XGBClassifier

from risk.config import SEED
from risk.features import FEATURES

ORDER = ("rule", "logistic", "xgboost")  # simplest first
CLICK_COUNTS = ["clicks_total", "clicks_before_start", "clicks_last_14"]
XGB_TRIALS = 24


class RuleModel:
    """What a teacher could do by hand: one point per warning sign, four at most."""

    def fit(self, x: pd.DataFrame, y) -> "RuleModel":
        return self

    def predict_proba(self, x: pd.DataFrame) -> np.ndarray:
        signs = [
            x["work_missing"] > 0,
            x["work_late"] > 0,
            x["days_inactive"] >= 14,
            x["score_mean"] < 50,
        ]
        share = sum(sign.astype(float) for sign in signs) / len(signs)
        return np.column_stack([1 - share, share])


def _log_clicks(x: pd.DataFrame) -> pd.DataFrame:
    return x.assign(**{name: np.log1p(x[name]) for name in CLICK_COUNTS})


def make(kind: str, params: dict):
    if kind == "rule":
        return RuleModel()
    if kind == "logistic":
        return make_pipeline(
            FunctionTransformer(_log_clicks),
            SimpleImputer(strategy="median", add_indicator=True),
            StandardScaler(),
            LogisticRegression(max_iter=2000, **params),
        )
    return XGBClassifier(
        objective="binary:logistic",
        tree_method="hist",
        monotone_constraints=tuple(FEATURES.values()),
        random_state=SEED,
        n_jobs=1,  # many settings run side by side instead
        **params,
    )


def search_space(kind: str) -> list[dict]:
    if kind == "rule":
        return [{}]
    if kind == "logistic":
        return [{"C": c} for c in (0.001, 0.01, 0.1, 1.0, 10.0)]
    rng = np.random.default_rng(SEED)
    return [
        {
            "n_estimators": int(rng.choice([150, 250, 400, 600])),
            "learning_rate": float(rng.choice([0.02, 0.04, 0.08])),
            "max_depth": int(rng.choice([3, 4, 5, 6])),
            "min_child_weight": int(rng.choice([1, 5, 20])),
            "subsample": float(rng.choice([0.7, 0.85, 1.0])),
            "colsample_bytree": float(rng.choice([0.5, 0.75, 1.0])),
            "reg_lambda": float(rng.choice([1.0, 5.0, 20.0])),
        }
        for _ in range(XGB_TRIALS)
    ]
