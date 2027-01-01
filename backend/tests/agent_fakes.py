"""A fake model for the agent tests: it says what the test tells it, including the worst."""

import json

from langchain_core.runnables import RunnableLambda

from app.agent.graph import Models
from app.agent.plan import Need, Plan
from app.agent.write import CheckedQuote, Draft


def need(tool, **about):
    return Need(tool=tool, **about)


def plan(*needs, action="use_tools", language="english", refusal=None):
    return Plan(language=language, action=action, refusal=refusal, needs=list(needs))


def draft(text, *quotes, about="it", notices=True, records="", comparison=None):
    """notices=False: the text is the record part. A quote is (number, sentence, same thing)."""
    quotes = [
        CheckedQuote(
            number=n,
            sentence=sentence,
            is_about=about,
            same_thing=same,
            same_people=True,
            people=[],
            gives_detail=True,
        )
        for n, sentence, same in quotes
    ]
    return Draft(
        quotes=quotes,
        comparison=comparison,
        records_text=records if notices else text,
        notices_text=text if notices else "",
    )


def quoting(title, sentence, text, same=True, **parts):
    """A draft that quotes the notice with this title, whatever number it was given."""

    def reply(message):
        start = message.index("Notices (JSON data):\n") + len("Notices (JSON data):\n")
        notices = json.JSONDecoder().raw_decode(message[start:])[0]
        number = next((n["number"] for n in notices if n["title"] == title), 99)
        return draft(text, (number, sentence, same), **parts)

    return reply


class Fake:
    """Two models that return what the test tells them, and remember what they were sent."""

    def __init__(self, planned, written=None):
        self.seen = []
        self.models = Models(self._model(planned), self._model(written))

    def _model(self, reply):
        def run(value):
            self.seen.append(value.to_string())
            if isinstance(reply, Exception):
                raise reply
            return reply(value.to_string()) if callable(reply) else reply

        return RunnableLambda(run)
