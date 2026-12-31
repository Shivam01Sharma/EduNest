# Search model: fine-tuning result

**Decision: the original `intfloat/multilingual-e5-small` stays.** The fine-tuned model scored lower
on a new test, so the rule written before training rejects it. The app was not changed.

Numbers: `results/embeddings.json` (test), `results/search_validation.json` (training),
`results/search_export.json` (ONNX).

## Result: one run on 339 new questions

| | Original | Fine-tuned | Difference (95% interval) |
|---|---|---|---|
| MRR | 0.8621 | 0.8284 | -0.0337 (-0.0787 to 0.0062) |
| Recall@1 | 0.8112 | 0.7640 | -0.0472 (-0.1085 to 0.0059) |
| Recall@5 | 0.9351 | 0.9056 | -0.0295 (-0.0649 to 0.0029) |
| MRR, English | 0.9738 | 0.9246 | -0.0492 (-0.0944 to -0.0105) |
| MRR, Hinglish | 0.7977 | 0.7729 | -0.0248 (-0.0778 to 0.0243) |
| Recall@5, English | 1.0000 | 0.9839 | -0.0161 (-0.0403 to 0.0000) |
| Recall@5, Hinglish | 0.8977 | 0.8605 | -0.0372 (-0.0880 to 0.0093) |

The correct notice moved up for 34 questions, down for 63 and stayed for 242. All four checks of the
rule failed. The interval of the total MRR difference includes zero, so the test does not prove that
the new model is worse in general; for English MRR the drop is clear.

## How it was done

- **Benchmark** (`evals/search/`): 79 topics of four notices with almost the same wording. Training
  has 720 questions, validation 108, test 339 (63% Hinglish). No topic is in two parts, and a check
  looks for near duplicates.
- **Training:** MultipleNegativesRankingLoss with the three other notices of the topic as hard
  negatives, four settings, three epochs, seed 2026, on a free Colab T4. The word table was not
  trained. The laptop ran out of memory.
- **Choice:** learning rate 5e-5, scale 50, epoch 2, on validation only. Validation MRR rose from
  0.9406 to 0.9616, but this gain did not carry over to the test.

## Possible reasons (not tested)

- Training questions follow sentence patterns; test questions were written one by one.
- 36 training topics are few, and the model may have learned their style.
- Validation has only 12 topics and the original model was already good on it, so it was a weak
  guide. The best of 12 checkpoints also looks better than it is.

A next attempt would need more varied questions, a larger validation part and a new test.

## Limits

All questions and notices are invented and come from the same writer. Each question searches 124
notices, so the scores do not describe a real school. The test part is now used: it must not guide
another training.

## Light CPU version

`search.export` writes the original model as ONNX, which runs without PyTorch. The limits were set
first: lowest cosine to PyTorch 0.999, validation MRR within 0.002.

| File | Size | Lowest cosine | Validation MRR | Passed |
|---|---|---|---|---|
| float32 | 471.4 MB | 1.0000 | 0.9406 | yes |
| 8-bit words | 182.8 MB | 0.9998 | 0.9360 | no |
| 8-bit | 119.0 MB | 0.9756 | 0.9469 | no |

PyTorch scores 0.9406 on validation. The app still uses PyTorch. Model files are not in Git; their
SHA-256 values are in the result files.
