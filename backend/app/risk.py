"""Score students with the saved risk model and explain each score in plain sentences.

Training and testing live in ml/. The reasons are SHAP values, worked out by XGBoost itself.
They say what moved the score, not what caused a student's difficulties.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import xgboost

from app.config import ROOT, get_settings

NOTE = (
    "These are signals, not causes. The model learned from UK university data and is not proven "
    "for Indian schools. Talk to the student before deciding anything."
)
MAX_SIGNALS = 3
SMALLEST_EFFECT = 0.05  # in log-odds; anything below hardly moves the score

Features = dict[str, float | None]


@dataclass(frozen=True)
class Assessment:
    score: float
    flagged: bool
    signals: list[str]
    model_version: str


@dataclass(frozen=True)
class Model:
    booster: xgboost.Booster
    features: list[str]
    threshold: float
    version: str


@lru_cache
def get_model() -> Model:
    folder = ROOT / "ml" / "artifacts" / get_settings().risk_model
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    booster = xgboost.Booster({"nthread": 1}, model_file=folder / "model.json")
    if booster.feature_names != meta["features"]:
        raise RuntimeError("The model file and its description do not match")
    return Model(booster, meta["features"], meta["threshold"], meta["version"])


def _count(number: float, thing: str) -> str:
    return f"{number:.0f} {thing}" + ("" if round(number) == 1 else "s")


def _missing(f: Features) -> str | None:
    if not f["work_missing"]:
        return None
    return f"{_count(f['work_missing'], 'piece')} of work not handed in, out of {f['work_due']:.0f}"


def _late(f: Features) -> str | None:
    return f"{_count(f['work_late'], 'piece')} of work handed in late" if f["work_late"] else None


def _hand_in(f: Features) -> str | None:
    early = f["days_early"]
    if early is None or early >= 2:
        return None
    if early <= -0.5:
        return f"Work is handed in about {_count(max(1, -early), 'day')} late on average"
    return "Work is handed in close to the deadline"


def _average(f: Features) -> str | None:
    score = f["score_mean"]
    return None if score is None else f"Average score so far is {score:.0f}%"


def _latest(f: Features) -> str | None:
    score = f["score_last"]
    return None if score is None else f"Latest known score is {score:.0f}%"


def _inactive(f: Features) -> str | None:
    days = f["days_inactive"]
    if not f["active_days"]:
        return "No online activity so far"
    return f"No online activity for {_count(days, 'day')}" if days >= 3 else None


def _rank(f: Features) -> str | None:
    below = f["clicks_rank"]
    return (
        f"Less online activity than {100 * (1 - below):.0f}% of the course" if below < 0.5 else None
    )


def _recent(f: Features) -> str | None:
    days = f["active_days_last_14"]
    return f"Active online on {_count(days, 'day')} of the last 14" if days <= 7 else None


def _drop(f: Features) -> str | None:
    return "Online activity fell in the last two weeks" if f["clicks_change"] <= -0.3 else None


# Features that say nearly the same thing share a group, and a group gives one sentence.
SENTENCES: list[tuple[tuple[str, ...], Callable[[Features], str | None]]] = [
    (("work_missing", "work_missing_share"), _missing),
    (("work_late",), _late),
    (("days_early",), _hand_in),
    (("score_mean",), _average),
    (("score_last",), _latest),
    (("days_inactive",), _inactive),
    (("clicks_rank", "clicks_total", "active_days"), _rank),
    (("active_days_last_14", "clicks_last_14"), _recent),
    (("clicks_change",), _drop),
]


def signals(features: Features, effects: dict[str, float]) -> list[str]:
    """Plain sentences for what raised the score most, strongest first."""
    found = []
    for names, sentence in SENTENCES:
        effect = sum(effects[name] for name in names)
        text = sentence(features) if effect >= SMALLEST_EFFECT else None
        if text:
            found.append((effect, text))
    found.sort(key=lambda item: -item[0])
    texts = [text for _, text in found]
    if features["scores_known"] == 1:
        # With one score, the average and the latest are the same number.
        average, latest = _average(features), _latest(features)
        if average in texts and latest in texts:
            texts.remove(latest)
    return texts[:MAX_SIGNALS]


def assess(rows: list[Features]) -> list[Assessment]:
    if not rows:
        return []
    model = get_model()
    table = np.array(
        [[np.nan if row[n] is None else row[n] for n in model.features] for row in rows],
        dtype=float,
    )
    data = xgboost.DMatrix(table, feature_names=model.features, nthread=1)
    scores = model.booster.predict(data)
    effects = model.booster.predict(data, pred_contribs=True)[:, :-1]
    return [
        Assessment(
            score=round(float(score), 3),
            flagged=bool(score >= model.threshold),
            signals=signals(row, dict(zip(model.features, map(float, effect), strict=True))),
            model_version=model.version,
        )
        for row, score, effect in zip(rows, scores, effects, strict=True)
    ]
