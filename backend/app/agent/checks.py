"""What code checks in an answer: numbers, denials, verdicts and guessed genders.

Every number in an answer must be in a tool result or in a quoted sentence.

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


_DENIES = re.compile(
    r"\bno (?:information|info|records?|data|details?)\b|\bcould not find\b|\bcannot find\b"
    r"|\bnot (?:available|mentioned|given|provided|listed|found)\b"
    r"|\b(?:jaa?nkaa?ri|information|record|data)\b(?: \w+){0,2} nahi|\bnahi (?:mil|diy|di gay)",
    re.I,
)


def denies_records(text: str) -> bool:
    """ "There is no information", although the records were found."""
    return _DENIES.search(text) is not None


def opens_with_verdict(text: str) -> bool:
    return re.match(r"\W*(?:ji,?\s+)?(?:yes|no|haan|nahi|nahin)\b", text, re.I) is not None


_LIMITS = {
    "percent": r"(\d+(?:\.\d+)?)\s*(?:percent|per cent|%)",
    "days": rf"\b(\d+|{'|'.join(sorted(ENGLISH))})\s+(?:(?:school|working)\s+)?days?\b",
    "marks": r"(\d+(?:\.\d+)?)\s*marks?\b",
}


def limit_in(quotes: list[str], limit: float | None, unit: str = "percent") -> bool:
    """Does a quote give this limit in this unit? None asks for any limit in the unit."""
    said = re.findall(_LIMITS[unit], " ".join(quotes), flags=re.I)
    numbers = {float(_WORDS.get(number.lower(), number)) for number in said}
    return bool(numbers) if limit is None else limit in numbers


_GENDER = re.compile(
    r"\b(?:he|she|his|her|hers|him|himself|herself)\b"
    r"|\b(?:absent|present|late|regular|flagged)\s+(?:nahi\s+)?(?:tha|thi|raha|rahi|hua|hui)\b"
    r"|\b(?:baith|de|likh|aa|ho)\s+(?:nahi\s+)?sak(?:ta|ti)\b",
    re.I,
)
_NEUTRAL = {"ta": "te", "tha": "the", "raha": "rahe", "hua": "hue"}
_NEUTRAL |= {"ti": "te", "thi": "the", "rahi": "rahe", "hui": "hue"}


def without_gender(text: str, records: list[dict], question: str) -> str | None:
    """Names instead of "he" and "she". The records hold no gender, so it would be a guess. None if
    code cannot tell who is meant. The user's own words may give the gender, then it stays."""
    if not _GENDER.search(text) or _GENDER.search(question):
        return text
    text = re.sub(
        r"\b(absent|present|late|regular|flagged)(\s+(?:nahi\s+)?)(tha|thi|raha|rahi|hua|hui)\b",
        lambda m: m[1] + m[2] + _NEUTRAL[m[3].lower()],
        text,
        flags=re.I,
    )
    text = re.sub(
        r"\b((?:baith|de|likh|aa|ho)\s+(?:nahi\s+)?sak)t[ai]\b(\s+hai\b)?",
        lambda m: f"{m[1]}te" + (" hain" if m[2] else ""),
        text,
        flags=re.I,
    )
    names = {record["student"]["name"] for record in records if "student" in record}
    teachers = any(record["tool"] == "timetable" for record in records)
    if _GENDER.search(text) and (len(names) != 1 or teachers):
        return None
    name = next(iter(names), "").split(" ")[0]
    for words, instead in (
        (r"(?:he|she)'s", f"{name} is"),
        (r"(?:he|she|him|himself|herself)", name),
        (r"(?:his|hers)", f"{name}'s"),
        (r"her(?=\s+(?!is\b|and\b|on\b|in\b|at\b|to\b|for\b|by\b)\w)", f"{name}'s"),
        (r"her", name),
    ):
        text = re.sub(rf"\b{words}\b", instead, text, flags=re.I)
    return text
