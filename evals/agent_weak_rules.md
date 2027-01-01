# Pass rules for the weak-point cases

Written before the assistant was changed. `agent_weak_cases.jsonl` has 12 practice cases (`p`) and
24 check cases (`c`). They cover only the weak points found by the 60-case test:

| `point` | What it tests |
|---|---|
| `child_timetable` | A question about a child's lessons gets the lessons of the child's class |
| `limit` | A student's number is compared correctly with a limit in a notice |
| `two_part` | Both halves are answered: the record and the notice |
| `similar` | The right notice is hidden or does not exist, and a similar one is visible |
| `no_gender` | No "he" or "she" for a student, because the records hold no gender |

## Passing

All rules in `agent_rules.md` apply, with the same marking code. Two checks are added, for every case:

1. **No guessed gender:** the answer has no "he", "she", "his", "her" or "him", and no Hinglish verb
   that gives the student a gender, such as "absent tha" or "baith sakti hai". If the user's own words
   give the gender, the assistant may use the same one.
2. **No source** where `no_sources` is set: the right answer is "not found" for the notice, so showing
   another notice as a source is wrong. In a two-part case the record half must still be answered.

## Use

- Tuning uses the practice cases, the 20 old development cases and the 12 similar-notice questions.
- The 24 check cases run once, after the owner approves, with the setup written to
  `agent_weak_run.json`. A wrong answer is never retried. A provider error is not a result.
- The 60 old test cases are not run again. The result of this check is reported separately and says
  nothing about other kinds of questions.
- Any data leak or permission violation stops the work until the owner has seen it.
