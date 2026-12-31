"""Search scores, their confidence intervals and the decision rule."""

import numpy as np

from search import config


def ranks(questions: np.ndarray, notices: np.ndarray, correct: np.ndarray) -> np.ndarray:
    """Place of the correct notice for each question, 1 = first. Vectors have length 1.

    A notice with exactly the same score counts as better, so ties never help a model.
    """
    scores = questions @ notices.T
    own = scores[np.arange(len(correct)), correct][:, None]
    return (scores >= own).sum(axis=1)


def summary(places: np.ndarray) -> dict[str, float]:
    result = {f"recall@{k}": float((places <= k).mean()) for k in config.RECALL_AT}
    return result | {"mrr": float((1 / places).mean())}


def topic_samples(topics: np.ndarray, repeats: int = config.REPEATS) -> np.ndarray:
    """How often each question counts in each sample. Whole topics are drawn with replacement."""
    names, index = np.unique(topics, return_inverse=True)
    rng = np.random.default_rng(config.SEED)
    drawn = rng.multinomial(len(names), np.full(len(names), 1 / len(names)), size=repeats)
    return drawn[:, index]


def interval(values: np.ndarray, samples: np.ndarray) -> list[float]:
    """95% interval of the mean of values."""
    means = (samples @ values) / samples.sum(axis=1)
    return [float(edge) for edge in np.percentile(means, [2.5, 97.5])]


def _values(places: np.ndarray) -> dict[str, np.ndarray]:
    result = {f"recall@{k}": (places <= k).astype(float) for k in config.RECALL_AT}
    return result | {"mrr": 1 / places}


def compare(old: np.ndarray, new: np.ndarray, topics: np.ndarray) -> dict:
    """Scores of both models on the same questions, and the difference."""
    samples = topic_samples(topics)
    before, after = _values(old), _values(new)
    return {
        name: {
            "original": float(before[name].mean()),
            "original_95": interval(before[name], samples),
            "fine_tuned": float(after[name].mean()),
            "fine_tuned_95": interval(after[name], samples),
            "difference": float((after[name] - before[name]).mean()),
            "difference_95": interval(after[name] - before[name], samples),
        }
        for name in before
    }


def decide(total: dict, english: dict, hinglish: dict) -> dict:
    """The rule in config.DECISION_RULE. Uses exact numbers, never rounded ones."""
    checks = {
        "mrr_is_higher": total["mrr"]["fine_tuned"] > total["mrr"]["original"],
        "mrr_difference_interval_is_above_zero": total["mrr"]["difference_95"][0] > 0,
        "recall@5_is_not_lower_for_english": (
            english["recall@5"]["fine_tuned"] >= english["recall@5"]["original"]
        ),
        "recall@5_is_not_lower_for_hinglish": (
            hinglish["recall@5"]["fine_tuned"] >= hinglish["recall@5"]["original"]
        ),
    }
    return {"checks": checks, "use_fine_tuned": all(checks.values())}
