# Model card: student risk model 1.0.0

Numbers come from `results/risk_validation.json`, `results/risk_model.json` and
`results/risk_shift.json`. Data source and licence: `docs/DATA.md`.

## Purpose

On day 60 of a course, estimate whether a student will end with **Fail or Withdrawn** instead of Pass
or Distinction, so that a teacher can check on them early. It supports a teacher's judgement and
decides nothing.

- **Users:** school admins, and teachers for their own classes. Parents never see a score or a hint.
- **Model:** XGBoost, 16 features, SHAP values for the reasons.
- **Files:** `ml/artifacts/risk-1.0.0/` (model and description).

## Data

OULAD: 32,593 enrolments at The Open University (UK), 2013 and 2014.

| | Presentations | Enrolments | Used on day 60 | Failed or withdrew later |
|---|---|---|---|---|
| Training and validation | 2013B, 2013J, 2014B | 21,333 | 17,531 | 43.4% |
| Final test | 2014J | 11,260 | 8,729 | 37.5% |

Left out: students who had left or not yet joined by day 60 (3,796 and 2,444), and students marked
Withdrawn without a date (6 and 87), because nobody can say if they were still there on day 60. That
second group is found through the outcome, which a live system could not do.

**Features:** online activity, days inactive, scores known so far, missing and late work. All use only
what was known on day 60. A test changes everything after the cutoff and fails if any feature moves;
it is also shown to catch four leaks made on purpose. Tutor-marked scores count only 14 days after the
deadline or hand-in, because OULAD does not say when work was marked.

**Never features:** gender, disability, region, age band, deprivation band. Education level, course
code and credits are also left out.

## How the model was chosen

Validation used 5 folds split by student, so nobody was in both training and validation. 90 runs are
logged in MLflow.

| ROC-AUC in validation | Day 30 | Day 60 | Day 90 |
|---|---|---|---|
| Simple rule (four warning signs) | 0.642 | 0.696 | 0.741 |
| Logistic regression | 0.750 | 0.815 | 0.856 |
| **XGBoost** | 0.755 | **0.819** | 0.862 |

- **Day 60** is the earliest day that reached 0.80, a level fixed before training.
- **XGBoost over logistic regression was a choice, not a clear win.** The rule fixed before training
  preferred the simpler model within 0.005, and picked logistic regression (difference 0.004). The
  project owner then chose XGBoost: slightly better at every cutoff and the planned technology. This
  was decided before the test outcomes were read.
- **Threshold 0.41** is the highest that caught 70% of at-risk students in validation.

## Final test, run once

| 2014J, day 60 | Result |
|---|---|
| ROC-AUC | **0.769** (95% interval 0.760 to 0.780) |
| PR-AUC | 0.681 (0.665 to 0.696); flagging at random gives 0.375 |
| Precision at the threshold | 0.593: about 6 of 10 flags are right |
| Recall at the threshold | 0.685: about 7 of 10 at-risk students are flagged |
| Safe students flagged by mistake | 28.2% |
| Average calibration gap | 0.068 (validation: 0.011) |

1,271 test rows belong to students who also appear in earlier presentations. Without them ROC-AUC is
0.763, precision 0.572 and recall 0.653.

Charts: [ROC](../results/risk_model/roc.png) ·
[precision and recall](../results/risk_model/precision_recall.png) ·
[calibration](../results/risk_model/calibration.png) ·
[groups](../results/risk_model/groups.png) ·
[SHAP](../results/risk_model/shap_importance.png)

## Weakest point: courses change

The test score is clearly below validation (0.769 against 0.819), and scores above about 0.5 are too
high: where the model said 87%, 54% failed or withdrew.

Course BBB explains much of it. Its earlier presentations had easy computer-marked quizzes, so known
scores averaged 78 to 81. In 2014J these quizzes were gone and the average was 59. The model read this
as many weak students: ROC-AUC there is 0.681 and 43% of safe students were flagged. AAA, a small
course, also gets far too many flags (61% of safe students).

Raw marks are not comparable between courses. Marks relative to the course average may help, but that
idea came from looking at the test set, so it needs new test data to prove. It was not used here.

## Differences between groups

| Test set | Students | ROC-AUC | Recall | Safe students flagged |
|---|---|---|---|---|
| Women | 3,694 | 0.714 | 0.659 | 32.6% |
| Men | 5,035 | 0.812 | 0.701 | 24.8% |
| Disability declared | 789 | 0.760 | 0.717 | 30.2% |
| None declared | 7,940 | 0.770 | 0.680 | 28.1% |
| Age 0-35 | 5,964 | 0.779 | 0.702 | 28.7% |
| Age 35-55 | 2,684 | 0.748 | 0.642 | 27.2% |

- **The model is worse for women.** Course BBB probably explains part of it: 88% of its test
  students are women, and it holds 42% of all women in the test. We have not shown that it explains
  everything.
- Safe students flagged ranges from 18% (Ireland) to 34% (South East) by region, and from 26% to 32%
  across deprivation bands, with no steady trend from poorer to richer areas.
- Only 81 students are aged 55 or over, too few to judge.

## Limits

- **Not proven for Indian schools.** It learned from adults studying online at a UK university. School
  children, daily classes and Indian exams are different. Before real use it would need data and a
  test from those schools.
- Clicks measure use of a website, not effort or understanding.
- The data is from 2013 and 2014. The drop above shows that one changed course can hurt it.
- The demo schools use invented records. Their scores show the screens working and prove nothing.

## Misuse to avoid

- Do not use a score for marks, promotion, admission, punishment, fees or streaming.
- Do not show it to parents or students, or use it to rank students or teachers.
- Do not read a reason as a cause. "Average score so far is 45%" is a signal that moved the score.
- Do not treat "not flagged" as safe: about 3 in 10 at-risk students are missed.
- Do not act without talking to the student first.
