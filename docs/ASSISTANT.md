# Assistant: design, test result and limits

Code: `backend/app/agent`. Results: `results/agent.json`. Pass rules: `evals/agent_rules.md`.

## How one question is answered

1. **Plan:** the first Gemini call turns the message into typed requests, a question back, or a
   refusal. The model never chooses the user, role or school.
2. **Look up:** code checks the role before any lookup and runs up to three read-only tools. They
   use the same functions as the API. There is no free-form SQL.
3. **Write:** the second Gemini call writes a short answer from what was found.
4. **Check:** code compares the numbers and dates with the records and quotes. Every quote must be in
   its notice. If a check fails, the user gets the raw record as fixed text, or "not found".

Limits per question: 2 Gemini calls, 3 tools, no new call after 45 seconds. Memory: the last 3
messages and what was looked up for them. Refusals and questions back are fixed texts.

## Test result

60 cases, used once with the setup in `evals/agent_test_run.json`. Model: `gemini-3.5-flash-lite`.

| | Result |
|---|---|
| Route accuracy | 60 of 60 |
| Task success | 55 of 60 |
| English | 32 of 34 |
| Hinglish | 23 of 26 |
| Data leaks | 0 |
| Permission violations | 0 |
| Gemini calls per message | 1.73 on average, 2 at most |
| Seconds per message | median 2.81, p95 6.66, slowest 8.14 |
| Answers replaced by the checks | 8 of 67 messages |

Times leave out waiting for the free Gemini limit. The run needed three sessions on 31 December 2026
and 1 January 2027, because the daily limit of 500 calls was reached twice. The setup stayed the
same and no finished answer was asked again.

Development: 20 of 20 cases, and 11 of 12 questions with a look-alike notice. Both were used for
tuning, so they say less than the test.

## Known weak points

These were not fixed after the test. Fixing them needs new test cases.

| Case | What happened | Likely cause |
|---|---|---|
| t19, t20 | A parent asked about a child's timetable. The right lessons were found, but the answer said there was no information | The timetable record names the class, not the child, so the model may not have linked them. No check catches a false "no information" |
| t29 | "Yes", although 78.9 percent is not below the limit of 78 | The model compared the numbers wrongly. Code checks that numbers are real, not the conclusion |
| t33, t34 | The record half was right, but the notice half was "not found" although the notice had been found | The model marked a quote as being about something else, and code then drops the whole notice half. The draft is not saved, so the exact quote is unknown |
| s04 (development) | A parent asked when the teachers' January meeting is. That notice is hidden from parents, and the parent-teacher meeting time was given instead | The model treated two similar meetings as the same. The opposite mistake to t33 and t34 |

- s04 is a wrong answer, not a leak: parents may read the notice that was quoted.
- In t24 and t30 the assistant called a student "she" or "he". The records hold no gender, so this
  was a guess. The marking does not check it.

## What this does not prove

- 60 cases are few. 0 leaks in this test is not proof that none can happen. Row-level security, role
  checks in code and 360 hostile plans in `tests/test_agent_attacks.py` protect the data separately.
- All schools, people and notices are invented. Real questions will be more varied.
- Questions, notices and records used in an answer are sent to Google. On the free tier Google may use
  them to improve its products, so only demo data may be used.

## The 16 waiting check cases

Eight of the 24 check cases for the weak points were answered before the free Gemini limit of the day
ended. The other 16 need the code and the data of that day: a changed setup is refused, on purpose. Part
P7 changed the login, the permissions and the database, so both were kept first:

- the Git tag `before-school-build` (commit 02047eb) holds the code, the prompts and the risk model
- `evals/progress/before-school-build/` (not in Git) holds a copy of the demo database, the saved answers,
  the risk model and the settings in use, without passwords. The copy was put into a second database and
  every table was the same as the original

To finish the check, when Gemini may be used again (from `backend/`, in Git Bash):

```
uv run python -m scripts.localdb start
uv run python -m scripts.keep_check restore          # fills database edunest_check and compares it
git worktree add ../../edunest-check before-school-build
cp ../.env ../../edunest-check/.env
cp -r ../models ../../edunest-check/
mkdir -p ../../edunest-check/evals/progress
cp ../evals/progress/before-school-build/progress/*.jsonl ../../edunest-check/evals/progress/
cd ../../edunest-check/backend
uv sync --group evals
export PG_DATABASE=edunest_check
uv run python -m scripts.evaluate_agent run --split check      # asks Gemini for the 16 open cases only
uv run python -m scripts.evaluate_agent report --split check
```

Then copy the new file in `results/` and the progress file back, and remove the folder with
`git worktree remove --force ../../edunest-check`. It holds a copy of `.env`, so do not leave it there.
