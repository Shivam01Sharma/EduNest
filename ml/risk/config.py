"""Decisions made before any model was trained. Changing one means a new model version."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "oulad"
INTERIM = ROOT / "data" / "interim"
RESULTS = ROOT / "results"

VERSION = "1.0.0"
ARTIFACT = ROOT / "ml" / "artifacts" / f"risk-{VERSION}"

SEED = 2026
FOLDS = 5
CUTOFFS = (30, 60, 90)
TEST_PRESENTATION = "2014J"  # the latest one; only risk.evaluate may read its outcomes

# OULAD says when work was handed in, not when it was marked. Tutor-marked scores are treated
# as known only this many days after the deadline or the submission, whichever is later.
MARKING_DAYS = 14

# Earliest cutoff whose validation ROC-AUC reaches this value. If none does, the best cutoff.
# Reason: a warning is only useful early, but it must be clearly better than guessing.
GOOD_ENOUGH_AUC = 0.80
# A simpler model wins if it is within this much ROC-AUC of the best one.
SIMPLER_MARGIN = 0.005
# In validation this rule picked logistic regression (0.815 against 0.819 on day 60). The project
# owner then chose XGBoost: slightly better at every cutoff and the planned technology. This was
# decided before any test outcome was read. Both facts are written into the results.
OWNER_CHOICE = "xgboost"
# Highest threshold that still catches this share of at-risk students in validation.
TARGET_RECALL = 0.70
# Above this, suspect leakage before believing the result.
SUSPICIOUS_AUC = 0.95

KEYS = ["code_module", "code_presentation", "id_student"]
COURSE = KEYS[:2]
# Never features. Used only to compare errors between groups.
PROTECTED = ["gender", "disability", "region", "age_band", "imd_band"]
