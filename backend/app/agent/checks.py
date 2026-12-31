"""Every number in an answer must be in a tool result or in a quoted sentence.

Dates are compared as day and month. Names that contain a number (9-A, Unit Test 2) are set aside
first, so that the 9 of a class can never excuse a wrong 9 in the answer.
"""

import re

MONTHS = (
    *("january", "february", "march", "april", "may", "june", "july"),
    *("august", "september", "october", "november", "december"),
)
_MONTH = "|".join(MONTHS)
_DAY = r"\d{1,2}(?:st|nd|rd|th)?"
_JOIN = r"\s*(?:,|and|aur|&|to|se|-)\s*"
_NAMES = (
    r"\bclass(?:es)?\s+\d{1,2}(?:\s*-?\s*[a-f]\b)?|\b\d{1,2}\s?-?[a-f]\b|\bunit test\s+\d\b"
    r"|\bperiod\s+\d\b|\b\d(?:st|nd|rd|th) period\b|\b20\d\d(?:-\d\d)?\b"
)
_ONES = "one two three four five six seven eight nine ten eleven twelve"
_WORDS = {word: n for n, word in enumerate(_ONES.split(), 1)} | {
    **{"ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhah": 6},
    **{"saat": 7, "aath": 8, "nau": 9, "das": 10, "zero": 0, "fifteen": 15, "twenty": 20},
}
ENGLISH = {*_ONES.split(), "fifteen", "twenty"}
_UNIT = (
    r"days?|din|dino|times?|baar|percent|marks?|students?|bachch\w+|weeks?|haft\w+|minutes?|hours?"
)
RISK_TALK = re.compile(
    r"\brisk|\bjokhim|\bkhatr|\bfail|\blikely\b|\bchances?\b|\bstruggl"
    r"|\bpass ho(?:ga|gi| ja| sak)|\bin danger",
    re.I,
)


def _read(text: str) -> tuple[set[tuple[int, str]], set[float]]:
    """(dates, other numbers) in a text."""
    text = re.sub(r"[\u2010-\u2015]", "-", text.lower()).replace("*", "")
    text = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", text)
    for month in MONTHS:
        text = re.sub(rf"\b{'sept?' if month == 'september' else month[:3]}\b\.?", month, text)
    dates: set[tuple[int, str]] = set()

    def iso(match: re.Match) -> str:
        dates.add((int(match[2]), MONTHS[int(match[1]) - 1]))
        return " "

    def named(match: re.Match) -> str:
        dates.update((int(day), match[2]) for day in re.findall(r"\d+", match[1]))
        return " "

    text = re.sub(r"\b20\d\d-(\d\d)-(\d\d)\b", iso, text)
    text = re.sub(rf"\b((?:{_DAY}{_JOIN})*{_DAY})\s+(?:of\s+)?({_MONTH})\b", named, text)
    text = re.sub(
        rf"\b({_MONTH})\s+({_DAY})\b(?!\s*(?:{_UNIT})\b|[.:]\d)",
        lambda m: named(re.match(r"(\S+) (\S+)", f"{m[2]} {m[1]}")),
        text,
    )
    text = re.sub(_NAMES, " ", text)
    numbers = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)}
    for word in re.findall(rf"\b({'|'.join(_WORDS)})\s+(?:school\s+)?(?:{_UNIT})\b", text):
        numbers.add(float(_WORDS[word]))
    return dates, numbers


HIDDEN = {"student_id", "class_id", "notice_id"}


def _collect(data, dates: set, numbers: set) -> None:
    if isinstance(data, dict):
        for key, value in data.items():
            if key not in HIDDEN:
                _collect(value, dates, numbers)
    elif isinstance(data, list | tuple):
        for value in data:
            _collect(value, dates, numbers)
    elif isinstance(data, str):
        more_dates, more_numbers = _read(data)
        dates |= more_dates
        numbers |= more_numbers
        # A source may say "three entry passes" and the answer "3 passes".
        words = re.findall(r"[a-z]+", data.lower())
        numbers |= {float(_WORDS[word]) for word in words if word in ENGLISH}
    elif isinstance(data, int | float) and not isinstance(data, bool):
        numbers.add(float(data))


def unsupported(answer: str, records: list[dict], quotes: list[str]) -> list[str]:
    """Numbers and dates in the answer that no tool result or quote contains."""
    dates: set[tuple[int, str]] = set()
    numbers: set[float] = set()
    _collect([*records, *quotes], dates, numbers)
    said_dates, said_numbers = _read(answer)
    wrong = [f"{day} {month}" for day, month in sorted(said_dates - dates)]
    return wrong + [f"{number:g}" for number in sorted(said_numbers - numbers)]
