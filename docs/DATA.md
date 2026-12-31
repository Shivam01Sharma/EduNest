# Data

## OULAD: Open University Learning Analytics Dataset

Used to train and test the student risk model.

- **What:** 22 presentations of 7 courses at The Open University (UK), 2013 and 2014. 32,593
  student-course enrolments by 28,785 anonymised students, and 10,655,280 rows of daily clicks.
- **Authors:** Jakub Kuzilek, Martin Hlosta and Zdenek Zdrahal, Knowledge Media Institute,
  The Open University.
- **Licence:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Sharing and adapting are
  allowed with credit. Changes made here: clicks are added up per day, and features and a model are
  derived from the tables. The raw files are not included in this repository.
- **Citation:** Kuzilek J., Hlosta M., Zdrahal Z. Open University Learning Analytics dataset.
  *Scientific Data* 4:170171 (2017). https://doi.org/10.1038/sdata.2017.171

### Where the file comes from

The [official page](https://research.stem.open.ac.uk/ouanalyse/open-dataset/) states the licence, but
on 31 December 2026 its download button had no link and the old address led to the home page. The file
is therefore taken from the [UCI Machine Learning
Repository](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset)
(https://doi.org/10.24432/C5KK69), where the same authors donated it under the same licence.

```
python data/download_oulad.py
```

This checks a fixed SHA-256 value and unpacks to `data/raw/oulad/`, which Git ignores. The row counts
match the published paper. In this copy missing values are written as `?`.

### What the data does not say

- **When work was marked.** Only the hand-in day is given. A score is treated as known 14 days after
  the deadline or hand-in, whichever is later, for tutor-marked work, and on that day for
  computer-marked work. This is our assumption.
- **When some students left.** A few students are marked Withdrawn without a date. Nobody can say if
  they had left by the cutoff day, so they are left out and counted in the results.

## Demo schools

Three fictional schools made by `backend/app/seed.py`. All names, marks, attendance and notices are
invented. They are never used to train or judge the model.

Each demo student also has an invented **OULAD-style feature record**, made by
`ml/risk/demo_records.py`, so that the risk screens have something to show. These records are not real
students and not rows from OULAD. They are labelled as demo data in the database and in every API
answer.
