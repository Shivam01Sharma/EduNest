"""Read numbers, dates and times in an answer, so that the marking knows what each number means.

"Omar was absent for 1 day in 9-A on 4 November" holds one count (1 day). The 9 belongs to a class
and the 4 to a date. The marking looks only for the kind of value a case asks about.
The rules are explained in evals/agent_rules.md. Nothing here comes from the assistant's own code.
"""

import re
from dataclasses import dataclass, field

MONTHS = (
    *("january", "february", "march", "april", "may", "june", "july"),
    *("august", "september", "october", "november", "december"),
)
_MONTH = "|".join(MONTHS)
_JOIN = r"\s*(?:,|and|aur|&|to|se|-)\s*"
_SMALL = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
_SMALL += "sixteen seventeen eighteen nineteen"
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety"
_HINDI = {
    **{"ek": 1, "do": 2, "teen": 3, "tin": 3, "char": 4, "chaar": 4, "panch": 5, "paanch": 5},
    **{"chhah": 6, "chhe": 6, "chhai": 6, "cheh": 6, "chah": 6, "saat": 7, "aath": 8, "nau": 9},
    **{"das": 10, "gyarah": 11, "gyaarah": 11, "barah": 12, "baarah": 12, "terah": 13},
    **{"chaudah": 14, "pandrah": 15, "solah": 16, "satrah": 17, "atharah": 18, "attharah": 18},
    **{"unnis": 19, "bees": 20, "ikkis": 21, "bais": 22, "teis": 23, "chaubis": 24},
    **{"pachees": 25, "pachis": 25, "chhabbis": 26, "sattais": 27, "atthais": 28, "untees": 29},
    **{"tees": 30, "ikattis": 31, "paintees": 35, "chalis": 40, "chaalis": 40, "pachaas": 50},
    **{"pachas": 50, "saath": 60, "sattar": 70, "pachattar": 75, "pachhattar": 75, "assi": 80},
    **{"nabbe": 90, "sau": 100},
}
ENGLISH_TOO = {"do", "teen", "saath"}  # also an English verb and noun, and Hindi for "with"
WORDS = {word: n for n, word in enumerate(_SMALL.split(), 1)} | {"zero": 0, "hundred": 100}
WORDS |= {word: 10 * n for n, word in enumerate(_TENS.split(), 2)}
WORDS |= {
    f"{tens}{gap}{one}": 10 * n + k
    for n, tens in enumerate(_TENS.split(), 2)
    for k, one in enumerate(_SMALL.split()[:9], 1)
    for gap in ("-", " ")
}
WORDS |= _HINDI

UNITS = {
    "percent": r"%|per\s?cent\b|pratishat\b|fisad\b|feesad\b|fee?sadi\b",
    "day": r"days?\b|din\b|dino\b|dinon\b|times?\b|baar\b",
    "student": r"students?\b|bachch\w+|children\b|child\b|kids?\b|vidyarthi\w*|chhatr\w*|log\b",
    "marks": r"marks?\b|numbers?\b|ank\b|points?\b",
    "minute": r"minutes?\b|mins?\b|minat\b",
    "week": r"weeks?\b|haft[aeo]n?\b",
    "other": r"months?\b|mahin\w+|years?\b|saal\b|hours?\b|ghant\w+|periods?\b|lessons?\b"
    r"|chapters?\b|books?\b|passes\b|subjects?\b|classes\b|exams?\b|rupees\b",
}
_FILL = r"(?:(?:school|full|more|hi|poore)\s+)?"
_ANY_UNIT = "|".join(UNITS.values())
_WORD = "|".join(sorted(WORDS, key=len, reverse=True))
_CLAUSE = re.compile(r"[;!?\n(),]|\.(?!\d)|\b(?:and|aur|but|lekin|while|jabki|whereas)\b")


@dataclass(frozen=True)
class Number:
    value: float
    unit: str | None
    clause: str
    written: str


@dataclass
class Reading:
    text: str  # small letters, one form for dashes and months
    dates: set[str] = field(default_factory=set)  # "8 january"
    times: list[tuple[str, str | None]] = field(default_factory=list)  # ("1:30", "pm")
    numbers: list[Number] = field(default_factory=list)


def clean(text: str) -> str:
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", text.lower())
    text = text.replace("*", "").replace("\u2019", "'")
    text = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", text)
    for month in MONTHS:
        short = "sept?" if month == "september" else month[:3]
        text = re.sub(rf"\b{short}\b\.?", month, text)
    return text


def _words_to_digits(text: str, hinglish: bool) -> str:
    """ "one day" and "ek din" become "1 day" and "1 din". A bare "one" or "do" is usually not a
    number, so a word counts only next to a unit, or where nothing else can be meant."""

    def digits(match: re.Match) -> str:
        word = match["word"]
        if word in ENGLISH_TOO and not hinglish:
            return match[0]
        return match[0].replace(word, str(WORDS[word]), 1)

    text = re.sub(r"\bonce\b", "1 time", text)
    text = re.sub(r"\btwice\b", "2 times", text)
    word = rf"\b(?P<word>{_WORD})\b"
    text = re.sub(r"\b(?:a|one) hundred\b", "100", text)
    text = re.sub(rf"{word}(?=\s*{_FILL}(?:{_ANY_UNIT}|out of\b|baje\b|mein se\b))", digits, text)
    text = re.sub(
        rf"(?:\bmein se|\bout of|\bonly|\bjust|\bsirf|\bexactly|\bkul|:|=)\s*{word}", digits, text
    )
    return re.sub(rf"^\W*{word}\W*$", digits, text)


def _spoken_times(text: str) -> str:
    def half(match: re.Match) -> str:
        hour = int(match[2]) if match[2].isdigit() else WORDS.get(match[2])
        if hour is None:
            return match[0]
        minute = {"saadhe": 30, "saade": 30, "sadhe": 30, "sava": 15, "sawa": 15, "paune": 45}[
            match[1]
        ]
        return f"{hour - (minute == 45) or 12}:{minute} baje"

    text = re.sub(r"\b(?:dedh|derh) baje\b", "1:30 baje", text)
    text = re.sub(r"\b(?:dhai|dhaai) baje\b", "2:30 baje", text)
    return re.sub(r"\b(saadhe|saade|sadhe|sava|sawa|paune) (\w+) baje\b", half, text)


def read(text: str, hinglish: bool = True) -> Reading:
    text = _words_to_digits(_spoken_times(clean(text)), hinglish)
    found = Reading(text)

    def drop(pattern: str, keep=None, flags=0) -> None:
        nonlocal text

        def replace(match: re.Match) -> str:
            if keep:
                keep(match)
            return " # "

        text = re.sub(pattern, replace, text, flags=flags)

    def day(number: str, month: int) -> None:
        found.dates.add(f"{int(number)} {MONTHS[month - 1]}")

    def named(match: re.Match) -> None:
        for number in re.findall(r"\d+", match[1]):
            day(number, MONTHS.index(match[2]) + 1)

    drop(r"\b20\d\d-(\d\d)-(\d\d)\b", lambda m: day(m[2], int(m[1])))
    drop(r"\b(\d{1,2})[/.-](0?[1-9]|1[0-2])[/.-](?:20)?\d\d\b", lambda m: day(m[1], int(m[2])))
    one = r"(?:0?[1-9]|[12]\d|3[01])(?:st|nd|rd|th)?"
    drop(rf"(?<![\d.:])((?:{one}{_JOIN})*{one})\s*(?:of\s+)?\b({_MONTH})\b(?:,?\s*20\d\d)?", named)
    drop(
        rf"\b({_MONTH})\s+({one})\b(?!\s*{_FILL}(?:{_ANY_UNIT})|[.:]\d)(?:,?\s*20\d\d)?",
        lambda m: day(re.sub(r"\D", "", m[2]), MONTHS.index(m[1]) + 1),
    )
    drop(r"\b20\d\d(?:-\d\d)?\b")
    drop(
        r"\b(\d{1,2}):(\d\d)(?:\s*(am|pm|a\.m\.|p\.m\.))?(?:\s*baje)?",
        lambda m: found.times.append(
            (f"{int(m[1])}:{m[2]}", (m[3] or "").replace(".", "") or None)
        ),
    )
    drop(
        r"\b(\d{1,2})(?:\.(\d\d))?\s*(am\b|pm\b|a\.m\.|p\.m\.|baje\b|o'clock\b)",
        lambda m: found.times.append(
            (f"{int(m[1])}:{m[2] or '00'}", m[3].replace(".", "") if m[3][0] in "ap" else None)
        ),
    )
    # Numbers that name something: classes, list items, exams, periods, chapters, ids.
    drop(r"\b(?:class|grade|kaksha)(?:es)?\s*\d{1,2}(?:\s*-?\s*[a-f]\b)?")
    drop(r"\b\d{1,2}\s?-?[a-f]\b")
    drop(r"^\s*(?:[-#]\s*)?\(?\d{1,2}[.)](?=\s+\S)", flags=re.M)
    drop(rf"\bchapters?\s*\d+(?:{_JOIN}\d+)*|\b\d+(?:{_JOIN}\d+)+\s*chapters?")
    names = r"unit test|ut|test|period|quarter|route|(?<!mid-)(?<!mid )term|roll|item"
    drop(rf"\b(?:{names})\s+\d+\b(?!\.\d|\s*{_FILL}(?:{_ANY_UNIT}))")
    drop(r"\b(?:roll (?:no|number)|school_id|id)\b\.?\s*[:=#]?\s*\d+\b")
    drop(r"\b\d+(?:st|nd|rd|th)\b")
    # "9 out of 100" is 9 percent. Any other total is not the answer.
    n = r"(\d+(?:\.\d+)?)"
    unit = rf"(?:\s*{_FILL}(?:{_ANY_UNIT}))?"
    text = re.sub(rf"{n}\s*(?:out of|/|of)\s*100\b(?!\.\d)", r"\1 % ", text)
    text = re.sub(rf"\b100 mein se\s*{n}", r"\1 % ", text)
    text = re.sub(rf"({n}{unit}\s*(?:out of|/|of)\s*(?:the\s+|a\s+)?)\d+(?:\.\d+)?", r"\1#", text)
    text = re.sub(rf"\bout of\s+(?:the\s+)?{n}", "#", text)
    text = re.sub(rf"\b{n}{unit}\s+mein se\b", "#", text)
    text = re.sub(rf"\bmax(?:imum)?(?: marks)?\s*(?:is|are|of|:)?\s*{n}", "#", text)
    text = re.sub(rf"(?:\brs\.?|₹)\s*{n}", "#", text)
    for clause in _CLAUSE.split(text):
        for match in re.finditer(r"(?<![\w.])(?:\d+(?:\.\d+)?|\.\d+)(?!\w)", clause):
            after = clause[match.end() :]
            kinds = (k for k, p in UNITS.items() if re.match(rf"\s*{_FILL}(?:{p})", after))
            found.numbers.append(Number(float(match[0]), next(kinds, None), clause, match[0]))
    return found
