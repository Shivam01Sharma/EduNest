import pandas as pd
import pytest

from risk.config import KEYS
from risk.data import Tables

COURSE_ID = ("AAA", "2013J")


@pytest.fixture
def tables() -> Tables:
    """Small invented course. Student 1 is steady, 2 fades, 3 never starts, 4 leaves on day
    20, 5 leaves on day 45, 6 joins on day 40."""

    def rows(columns, values):
        return pd.DataFrame([(*COURSE_ID, *value) for value in values], columns=columns)

    clicks = [(1, day, 10) for day in range(-5, 100, 2)]
    clicks += [(2, day, 5) for day in range(0, 12)] + [(2, 70, 40)]
    clicks += [(4, 3, 8), (5, 10, 8), (5, 29, 8), (6, 41, 8)]
    return Tables(
        registrations=rows(
            [*KEYS, "date_registration", "date_unregistration"],
            [
                (1, -30, None),
                (2, -30, None),
                (3, -10, None),
                (4, -30, 20),
                (5, -30, 45),
                (6, 40, None),
            ],
        ).astype({"date_unregistration": float}),
        daily=rows([*KEYS, "date", "clicks"], clicks),
        work=rows(
            [*KEYS[:2], "id_assessment", "kind", "due"],
            [(101, "TMA", 14), (102, "CMA", 25), (103, "TMA", 28), (104, "TMA", 80)],
        ),
        submissions=pd.DataFrame(
            [
                (101, 1, 12, 0, 80.0),
                (102, 1, 25, 0, 60.0),
                (103, 1, 27, 0, 10.0),
                (104, 1, 79, 0, 90.0),
                (101, 2, 16, 0, 50.0),
                (102, 2, 40, 0, 30.0),
                (101, 5, -1, 1, 70.0),
            ],
            columns=["id_assessment", "id_student", "submitted", "banked", "score"],
        ),
    )
