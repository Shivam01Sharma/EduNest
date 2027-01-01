"""The weak points found by the 60-case test, each fixed by a general rule in code. The names and
numbers here are not from the test cases."""

import pytest

from app.agent.checks import denies_records, without_gender
from app.agent.replies import TEXTS
from app.agent.write import Comparison, compared, other_people, readable
from tests.agent_fakes import draft, need, plan, quoting
from tests.conftest import B

NOT_FOUND = TEXTS["no_notice"][0]
RULE = "Students need at least 80 percent attendance to sit the annual exams."
LETTER = "The class teacher writes to parents if attendance falls below 85 percent."
TITLE = "Attendance needed for exams"
SEARCH = need("search_notices", query="Attendance needed for exams: how much attendance")


# 1. A child's timetable


def test_child_and_class_questions(ask):
    found = ask("parent2", plan(need("timetable", weekday="Monday")), None)
    result = found["tools"][0]["result"]
    assert (result["student"]["name"], result["class"]["class_name"]) == ("Dev Thakur", "9-A")
    assert found["answer"].startswith("Timetable of Dev Thakur: Monday period 1")
    found = ask("teacher1", plan(need("timetable", class_name="9-A", weekday="Monday")), None)
    assert "student" not in found["tools"][0]["result"]


@pytest.mark.parametrize(
    "said",
    [
        "There is no information about Dev in the records.",
        "Dev ke baare mein koi jankari nahi hai.",
        "The timetable is not available.",
    ],
)
def test_found_records_are_never_denied(ask, said):
    assert denies_records(said)
    wish = need("timetable", student="Dev", weekday="Monday")
    done = ask("parent2", plan(wish), draft(said, notices=False))
    assert done["answer"].startswith("Timetable of Dev Thakur")
    assert "records were found" in done["note"]


# 2. A number and a limit


def record(percent, **more):
    student = {"student_id": 1, "name": "Mira Rao", "class_name": "9-A"}
    days = {"days_absent": 20, "days_late": 3}
    return [{"tool": "attendance", "student": student, "attended_percent": percent, **days, **more}]


@pytest.mark.parametrize(
    ("percent", "yes_when", "start", "place"),
    [
        (79.9, "at_or_above_limit", "No.", "below the limit"),
        (80, "at_or_above_limit", "Yes.", "exactly at the limit"),
        (80.1, "at_or_above_limit", "Yes.", "above the limit"),
        (80, "above_limit", "No.", "exactly at the limit"),
        (79.9, "below_limit", "Yes.", "below the limit"),
        (80, "below_limit", "No.", "exactly at the limit"),
        (80.9, "below_limit", "No.", "above the limit"),
        (80, "at_or_below_limit", "Yes.", "exactly at the limit"),
    ],
)
def test_code_decides_on_which_side_of_the_limit(percent, yes_when, start, place):
    asked = Comparison(number=percent, limit=80, yes_when=yes_when)
    text = compared(asked, record(percent), [RULE], "english")
    assert text == f"{start} Mira Rao's attendance is {percent:g} percent, {place} of 80 percent."
    hindi = compared(asked, record(percent), [RULE], "hinglish")
    assert hindi.startswith("Haan." if start == "Yes." else "Nahi.")


def test_marks_and_days_can_be_compared_too():
    row = {"exam": "Mid-Term", "subject": "Hindi", "percent": 35, "marks": 28, "max_marks": 80}
    records = [{"tool": "results", "student": {"name": "Mira Rao"}, "results": [row]}]
    quote = ["Students need at least 35 percent in each subject to pass."]
    asked = Comparison(number=35, limit=35, yes_when="at_or_above_limit")
    text = compared(asked, records, quote, "english")
    assert text == (
        "Yes. Mira Rao's Mid-Term Hindi is 35 percent, exactly at the limit of 35 percent."
    )
    asked = Comparison(number=3, limit=5, yes_when="below_limit")
    assert compared(asked, record(90), ["Up to five days are allowed."], "english").startswith(
        "Yes"
    )


@pytest.mark.parametrize(("number", "limit"), [(91, 80), (79.9, 85), (20, 80)])
def test_numbers_that_are_not_in_the_data_are_not_compared(number, limit):
    asked = Comparison(number=number, limit=limit, yes_when="at_or_above_limit")
    assert compared(asked, record(79.9), [RULE], "english") is None


def about_rhea(ask, sentence, yes_when, limit, records="", text="Yes, it is enough.", **more):
    """Rhea Jain of Lotus Lake has 77.2 percent. The model always says yes."""
    asked = Comparison(number=77.2, limit=limit, yes_when=yes_when) if yes_when else None
    written = quoting(TITLE, sentence, text, records=records, comparison=asked)
    needs = [need("attendance", student="Rhea"), SEARCH, *more.get("needs", [])]
    return ask("parent42", plan(*needs), written, school=B)


def test_the_model_cannot_overrule_the_comparison(ask):
    done = about_rhea(ask, RULE, "at_or_above_limit", 80, records="Yes, 77.2 is above 80 percent.")
    assert done["answer"] == (
        "No. Rhea Jain's attendance is 77.2 percent, below the limit of 80 percent."
    )
    assert done["sources"][0]["quote"] == RULE
    done = about_rhea(ask, LETTER, "below_limit", 85)
    assert done["answer"].startswith("Yes. Rhea Jain's attendance is 77.2 percent")


def test_a_verdict_that_code_cannot_work_out_is_not_shown(ask):
    done = about_rhea(ask, RULE, None, 80, records="Yes, Rhea has enough with 77.2 percent.")
    assert "Yes" not in done["answer"]
    assert "77.2%" in done["answer"]
    assert RULE in done["answer"]


def test_a_third_answer_stays_beside_the_verdict(ask):
    lesson = need("timetable", student="Rhea", weekday="Monday", subject="Hindi")
    records = "Yes, 77.2 percent is fine. The Hindi lesson is on Monday."
    done = about_rhea(ask, RULE, "at_or_above_limit", 80, records, needs=[lesson])
    assert done["answer"].startswith("No. Rhea Jain's attendance is 77.2 percent")
    assert done["answer"].endswith("80 percent. The Hindi lesson is on Monday.")


# 3. Two-part questions and similar notices


def two_part(ask, *quotes, text="At least 80 percent is needed.", records="77.2 percent."):
    def reply(message):
        number = quoting(TITLE, "", "")(message).quotes[0].number
        made = draft(text, *[(number, sentence, True) for sentence, _ in quotes], records=records)
        for quote, (_, changes) in zip(made.quotes, quotes, strict=True):
            for name in changes:
                setattr(quote, name, False)
        return made

    return ask("parent42", plan(need("attendance", student="Rhea"), SEARCH), reply, school=B)


def test_a_wrong_extra_quote_does_not_drop_the_right_one(ask):
    done = two_part(ask, (RULE, []), (LETTER, ["same_thing"]))
    assert done["answer"] == "77.2 percent. At least 80 percent is needed."
    assert [source["quote"] for source in done["sources"]] == [RULE]


@pytest.mark.parametrize("name", ["same_thing", "same_people", "gives_detail"])
def test_a_similar_notice_is_still_not_an_answer(ask, name):
    done = two_part(ask, (RULE, [name]))
    assert (done["answer"], done["sources"]) == (f"77.2 percent. {NOT_FOUND}", [])


@pytest.mark.parametrize(
    ("asked", "said", "other"),
    [
        (["teachers"], ["teachers", "parents"], True),
        (["teachers"], ["students"], True),
        (["teachers"], ["teachers"], False),
        (["parents"], ["teachers"], True),
        (["parents", "teachers"], ["teachers", "parents"], False),
        (["parents"], ["parents", "teachers"], False),
        (["students"], ["parents"], False),
        ([], ["teachers"], False),
        (["teachers"], [], False),
    ],
)
def test_code_compares_who_takes_part(asked, said, other):
    assert other_people(frozenset(asked), said) is other


def test_the_model_cannot_call_other_people_the_same(ask):
    """The model says that everything fits, but its own list of people does not."""
    title, sentence = "Parent-teacher meeting", "Please bring your child's report card."

    def reply(message):
        made = quoting(title, sentence, "Bring the report card.")(message)
        made.quotes[0].people = ["parents", "teachers"]
        return made

    about = {"query": "Parent-teacher meeting in January: what to bring"}
    done = ask("parent2", plan(need("search_notices", **about, people=["teachers"])), reply)
    assert (done["outcome"], done["sources"]) == ("not_found", [])
    both = plan(need("search_notices", **about, people=["teachers", "parents"]))
    assert ask("parent2", both, reply)["answer"] == "Bring the report card."


def test_a_number_from_a_dropped_quote_is_not_shown(ask):
    done = two_part(ask, (RULE, []), (LETTER, ["same_thing"]), text="Below 85 percent.")
    assert "85" not in done["answer"]
    assert done["answer"] == f"77.2 percent. {NOT_FOUND}"


def test_one_bad_half_does_not_change_the_other(ask):
    done = two_part(ask, (RULE, []), records="99 percent.")
    assert "99" not in done["answer"]
    assert "77.2%" in done["answer"]
    assert done["answer"].endswith("At least 80 percent is needed.")


# 4. No guessed gender

MIRA = [{"tool": "student_risk", "student": {"name": "Mira Rao"}}]


@pytest.mark.parametrize(
    ("said", "shown"),
    [
        ("The score is 0.9 and she is flagged.", "The score is 0.9 and Mira is flagged."),
        ("His score is 0.9.", "Mira's score is 0.9."),
        ("Her score is 0.9. Help her.", "Mira's score is 0.9. Help Mira."),
        ("He's flagged.", "Mira is flagged."),
        ("Mira 2 din absent thi.", "Mira 2 din absent the."),
        ("Mira exam mein baith sakta hai.", "Mira exam mein baith sakte hain."),
        (
            "Attendance 80 percent rahi. The other one.",
            "Attendance 80 percent rahi. The other one.",
        ),
    ],
)
def test_a_guessed_gender_becomes_the_name(said, shown):
    assert without_gender(said, MIRA, "What is the score?") == shown


def test_the_users_own_words_may_give_the_gender():
    assert without_gender("Yes, she is.", MIRA, "Is she flagged?") == "Yes, she is."


def test_a_gender_of_an_unclear_person_falls_back_to_the_record(ask):
    wish = need("timetable", student="Dev", weekday="Monday")
    done = ask("parent2", plan(wish), draft("She teaches it at 8:00 am.", notices=False))
    assert done["answer"].startswith("Timetable of Dev Thakur")
    done = ask(
        "teacher1", plan(need("class_risk", class_name="9-A")), draft("He is.", notices=False)
    )
    assert "students of Class 9-A are flagged" in done["answer"]


# 5. No database words in an answer


def test_the_model_sees_words_and_no_ids(ask):
    data = [{"student": {"student_id": 7, "name": "Mira"}, "flagged": False, "max_marks": 40}]
    assert readable(data) == [{"student": {"name": "Mira"}, "flagged": "no", "max marks": 40}]
    wish = need("student_risk", student="Dev Thakur")
    done = ask("teacher1", plan(wish), draft("Here.", notices=False))
    sent = done["seen"][1]
    assert '"flagged": "' in sent
    assert "student_id" not in sent
    assert done["tools"][0]["result"]["flagged"] in (True, False)  # the log keeps the raw record
