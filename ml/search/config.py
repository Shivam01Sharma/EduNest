"""Decisions made before any training. The rule for using the new model is in this file."""

from search.benchmark import ROOT

RESULTS = ROOT / "results"
MODELS = ROOT / "models"  # not in Git
BASE = "intfloat/multilingual-e5-small"
BASE_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
VERSION = "edunest-e5-small-1.0.0"

SEED = 2026
RECALL_AT = (1, 5)
REPEATS = 10_000  # bootstrap samples

# The approved benchmark. A changed file is refused.
BENCHMARK_SHA256 = {
    "train": "ed07d51fe7cb490be0fa6a270199aa28baab86179ed1ab6162fcf6c20a92f4cb",
    "validation": "0af62ae619528c9c90b10adbdf1fae6e5542fd5603b0b868710ec085ff9b9646",
    "test": "0889e7295b9f4cf154685b80d409bf7b1816853b5db13d8b646d86e32c18c218",
}

DECISION_RULE = (
    "Use the fine-tuned model only if all of these are true on the new test part: "
    "(1) its MRR is higher; "
    "(2) the 95% confidence interval of the MRR difference, with whole topics drawn again, "
    "is above zero; "
    "(3) its recall@5 is not lower for English; "
    "(4) its recall@5 is not lower for Hinglish. "
    "Otherwise keep the original model. Each model is run once on the test part. "
    "Each question searches all notices of its own part."
)
