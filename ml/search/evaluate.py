"""Compare the original and the fine-tuned model once on the test part.

    python -m search.evaluate

Refuses a second run for the same model version. Writes results/embeddings.json.
"""

import json
from datetime import date

import numpy as np

from risk.metrics import provenance, write_json
from search import benchmark, config, metrics
from search.encode import file_sha256, load_model, rank_part, refuse_changed_benchmark

COMMAND = "python -m search.evaluate"
RESULT = config.RESULTS / "embeddings.json"
LIMITS = [
    "All questions and notices are invented and come from the same writer, in every part.",
    "Training questions follow sentence patterns that are filled with facts; the test questions "
    "were written one by one.",
    "Each question searches 124 test notices with one vector each. A real school has other "
    "notices, longer ones and older versions, so these scores do not carry over to the app.",
    "The four notices of a topic share their wording on purpose. Real notices differ more.",
    "The original model already did well on validation, so validation could say little about "
    "which settings are best.",
]


def refuse_second_test() -> None:
    if RESULT.exists():
        done = json.loads(RESULT.read_text(encoding="utf-8"))["model_version"]
        if done == config.VERSION:
            raise SystemExit(f"{done} was already tested. A new test needs new questions.")


def rounded(value):
    if isinstance(value, dict):
        return {key: rounded(item) for key, item in value.items()}
    if isinstance(value, list):
        return [rounded(item) for item in value]
    return round(value, 4) if isinstance(value, float) else value


def report(part: benchmark.Part, old: np.ndarray, new: np.ndarray) -> dict:
    """Scores and the decision. The rule uses exact numbers; rounding comes last."""
    topics = np.array([q.topic for q in part.questions])
    languages = np.array([q.language for q in part.questions])
    groups = {"all": np.ones(len(topics), dtype=bool)} | {
        name: languages == name for name in ("english", "hinglish")
    }
    scores = {name: metrics.compare(old[m], new[m], topics[m]) for name, m in groups.items()}
    return {
        "sizes": {
            "topics": len(part.topics),
            "notices": len(part.notices),
            "questions": {name: int(m.sum()) for name, m in groups.items()},
        },
        "scores": rounded(scores),
        "questions_changed": {
            "correct_notice_higher": int((new < old).sum()),
            "same_place": int((new == old).sum()),
            "correct_notice_lower": int((new > old).sum()),
        },
        "decision": {
            "rule": config.DECISION_RULE,
            **metrics.decide(scores["all"], scores["english"], scores["hinglish"]),
        },
        "places": {
            q.id: [int(a), int(b)] for q, a, b in zip(part.questions, old, new, strict=True)
        },
    }


def main() -> None:
    refuse_second_test()
    refuse_changed_benchmark()
    source = provenance(COMMAND)
    if source["uncommitted_code"]:
        raise SystemExit("Commit the code first, so the result names the code that made it.")
    weights = config.MODELS / config.VERSION / "model.safetensors"
    chosen = json.loads((config.RESULTS / "search_validation.json").read_text(encoding="utf-8"))
    if file_sha256(weights) != chosen["model_sha256"]:
        raise SystemExit("This is not the model chosen on validation.")

    part = benchmark.load("test")
    old = rank_part(load_model(), part)
    new = rank_part(load_model(str(weights.parent)), part)
    result = report(part, old, new)
    write_json(
        RESULT,
        {
            "what": "Original and fine-tuned search model, once on the new test part",
            "model_version": config.VERSION,
            "source": source,
            "tested_on": date.today().isoformat(),
            "base_model": {"name": config.BASE, "revision": config.BASE_REVISION},
            "fine_tuned_sha256": chosen["model_sha256"],
            "benchmark_sha256": config.BENCHMARK_SHA256,
            "intervals": f"95%, whole topics drawn again {config.REPEATS} times",
            "limits": LIMITS,
            "places_are": "[original, fine-tuned] place of the correct notice, 1 = first",
            **result,
        },
    )
    print(json.dumps({"scores": result["scores"], "decision": result["decision"]}, indent=1))


if __name__ == "__main__":
    main()
