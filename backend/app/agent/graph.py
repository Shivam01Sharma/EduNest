"""The LangGraph agent: plan, look up, write.

    plan ──> look_up ──> write ──> end
      │         │
      └─────────┴──> end   (a question back, or a refusal: no second model call)

There is no loop, so a question costs at most two model calls and three tool calls. Text is shown
only after its checks, which is why the answer is streamed sentence by sentence and not word by
word from the model.
"""

import datetime as dt
import re
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, TypedDict

from langchain_core.exceptions import OutputParserException
from langchain_core.runnables import Runnable
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from pydantic import BaseModel, ValidationError
from sqlalchemy import select

from app import scope
from app.agent import plan as planning
from app.agent import replies, tools
from app.agent import write as writing
from app.agent.checks import RISK_TALK
from app.config import get_settings
from app.models import ExamResult, Role, School, SchoolClass, Student, Subject
from app.rag.answer import ProviderError

MAX_TOOLS = 3
MAX_CALLS = 2
MAX_SECONDS = 45  # no new model call is started after this
CALL_SECONDS = 20
MAX_TOKENS = 2048  # per model call
HISTORY = 3  # earlier messages the planner sees


@dataclass(frozen=True)
class Models:
    planner: Runnable
    writer: Runnable


@dataclass
class Run:
    """One question. Holds everything the graph's steps share."""

    ctx: tools.Context
    models: Models
    question: str
    history: list[dict]
    started: float = field(default_factory=time.perf_counter)
    calls: int = 0
    tokens: dict[str, int] = field(default_factory=lambda: {"input": 0, "output": 0})
    model_seconds: float = 0


class State(TypedDict, total=False):
    plan: planning.Plan
    found: list[tools.Result]
    routes: list[str]
    outcome: str
    text: str
    sources: list
    note: str | None


@lru_cache
def get_models(retries: int = 2) -> Models:
    from langchain_google_genai import ChatGoogleGenerativeAI

    settings = get_settings()
    if not settings.gemini_api_key.get_secret_value():
        raise ProviderError("GEMINI_API_KEY is not set")
    model = ChatGoogleGenerativeAI(
        model=settings.answer_model,
        api_key=settings.gemini_api_key,
        timeout=CALL_SECONDS,
        max_retries=retries,
        max_output_tokens=MAX_TOKENS,
    )

    def giving(schema: type[BaseModel]) -> Runnable:
        return model.with_structured_output(schema, method="json_schema", include_raw=True)

    return Models(giving(planning.Plan), giving(writing.Draft))


def _call(run: Run, prompt: Runnable, model: Runnable, values: dict) -> Any | None:
    """One model call. None means that the model answered in a form we cannot read."""
    if run.calls >= MAX_CALLS or time.perf_counter() - run.started > MAX_SECONDS:
        raise ProviderError("The limit for one question is reached")
    run.ctx.db.rollback()  # do not keep a database connection while waiting
    message = prompt.invoke(values)
    run.calls += 1
    start = time.perf_counter()
    try:
        reply = model.invoke(message)
    except (OutputParserException, ValidationError):
        return None
    except Exception as error:
        raise ProviderError(type(error).__name__) from error
    finally:
        run.model_seconds += time.perf_counter() - start
    if isinstance(reply, dict):
        usage = getattr(reply["raw"], "usage_metadata", None) or {}
        run.tokens["input"] += usage.get("input_tokens", 0)
        run.tokens["output"] += usage.get("output_tokens", 0)
        return reply["parsed"]
    return reply


def _about(run: Run) -> dict[str, str]:
    """What the planner may know: this user's own school, children or classes."""
    ctx, school_id = run.ctx, run.ctx.user.school_id
    names = {
        row.id: tools.class_name(row)
        for row in ctx.db.scalars(scope.classes(ctx.user).order_by(SchoolClass.id))
    }
    known = f"can see the classes {', '.join(names.values())}."
    if ctx.user.role is Role.parent:
        rows = ctx.db.scalars(scope.students(ctx.user).order_by(Student.id))
        children = ", ".join(f"{row.full_name} ({names[row.class_id]})" for row in rows)
        known = f"has these children at the school: {children}."
    subjects = ctx.db.scalars(
        select(Subject.name).where(Subject.school_id == school_id).order_by(Subject.id)
    )
    exams = ctx.db.scalars(
        select(ExamResult.exam_name).where(ExamResult.school_id == school_id).distinct()
    )
    return {
        "school": ctx.db.scalar(select(School.name).where(School.id == school_id)),
        "role": ctx.user.role.value,
        "known": known,
        "subjects": ", ".join(subjects),
        "exams": ", ".join(sorted(exams)),
    }


def plan(state: State, runtime: Runtime[Run]) -> State:
    run = runtime.context
    values = planning.values(run.question, run.history[-HISTORY:], run.ctx.today, **_about(run))
    made = _call(run, planning.prompt, run.models.planner, values)
    if made is None:
        made = planning.Plan(language="english", action="ask_back")
    if made.action == "refuse":
        return _stop(made, "refuse", made.refusal or "off_topic")
    if made.action == "ask_back" or not made.needs:
        return _stop(made, "clarify", "unclear")
    needs: list[planning.Need] = []
    for need in made.needs:
        if need not in needs:
            needs.append(need)
    made.needs = needs[:MAX_TOOLS]
    try:
        tools.check_allowed(run.ctx.user, needs)  # also the ones above the limit
    except tools.Refused as refused:
        return _stop(made, "refuse", refused.name)
    return {"plan": made}


def _stop(made: planning.Plan, route: str, name: str, options: tuple[str, ...] = ()) -> State:
    text = replies.text(name, made.language, options=", ".join(options))
    return {"plan": made, "routes": [route], "outcome": route, "text": text, "sources": []}


def look_up(state: State, runtime: Runtime[Run]) -> State:
    run, made = runtime.context, state["plan"]
    try:
        found = [tools.use(run.ctx, need, run.question) for need in made.needs]
    except tools.AskBack as ask:
        return _stop(made, "clarify", ask.name, tuple(ask.options))
    except tools.Refused as refused:
        return _stop(made, "refuse", refused.name)
    return {"found": found, "routes": list(dict.fromkeys(result.route for result in found))}


def write(state: State, runtime: Runtime[Run]) -> State:
    run, made, found = runtime.context, state["plan"], state["found"]
    hits, draft = writing.notices_for(found), None
    if hits or writing.records_for(found):
        about = {
            "school": run.ctx.db.scalar(
                select(School.name).where(School.id == run.ctx.user.school_id)
            ),
            "language": "Hinglish" if made.language == "hinglish" else "English",
            "today": f"{run.ctx.today:%A}, {run.ctx.today.isoformat()}",
        }
        values = writing.values(run.question, found, hits, run.history[-HISTORY:], **about)
        draft = _call(run, writing.prompt, run.models.writer, values)
    done = writing.finish(draft, found, hits, made.language, run.question)
    if run.ctx.user.role is Role.parent and RISK_TALK.search(done.text):
        return _stop(made, "refuse", "risk_for_parent") | {"note": "risk talk for a parent"}
    return {
        "outcome": done.outcome,
        "text": done.text,
        "sources": done.sources,
        "note": done.note,
    }


def _next(step: str):
    return lambda state: END if "outcome" in state else step


@lru_cache
def get_graph():
    graph = StateGraph(State, context_schema=Run)
    graph.add_node("plan", plan)
    graph.add_node("look_up", look_up)
    graph.add_node("write", write)
    graph.add_edge(START, "plan")
    graph.add_conditional_edges("plan", _next("look_up"), ["look_up", END])
    graph.add_conditional_edges("look_up", _next("write"), ["write", END])
    graph.add_edge("write", END)
    return graph.compile()


def understood(state: State) -> dict:
    """What later messages may build on. No answers and no notice text are kept for the model, so
    an instruction hidden in a notice cannot come back through the memory."""
    if state["outcome"] in ("clarify", "refuse"):
        return {"asked_back" if state["outcome"] == "clarify" else "refused": state["text"]}
    looked_up = []
    for need, result in zip(state["plan"].needs, state["found"], strict=True):
        wish = need.model_dump(mode="json", exclude_none=True)
        looked_up.append(wish | dict(result.data.get("student") or result.data.get("class") or {}))
    for item in looked_up:
        if "name" in item:
            item["student"] = item.pop("name")
        item.pop("student_id", None)
        item.pop("class_id", None)
    return {"looked_up": looked_up}


@dataclass(frozen=True)
class Event:
    kind: str  # route, tool, answer, sources or finish
    data: dict


def sentences(text: str) -> list[str]:
    return re.findall(r"\S.*?(?:[.!?](?=\s+[A-Z])|$)\s*", text, flags=re.S)


def answer(
    ctx: tools.Context, models: Models, question: str, history: list[dict] | None = None
) -> Iterator[Event]:
    """Answer one message. The last event, finish, holds the complete log entry."""
    run = Run(ctx, models, question, history or [])
    state: State = {}
    shown_route = False
    for update in get_graph().stream(
        {}, context=run, stream_mode="updates", config={"recursion_limit": 6}
    ):
        for step, change in update.items():
            state |= change or {}
            if step == "look_up" and "found" in state:
                shown_route = True
                yield Event("route", {"routes": state["routes"]})
                for result in state["found"]:
                    yield Event("tool", _logged(result))
    if not shown_route or state["routes"] == ["refuse"]:
        yield Event("route", {"routes": state["routes"]})
    for sentence in sentences(state["text"]):
        yield Event("answer", {"text": sentence})
    sources = [
        {
            "notice_id": source.notice_id,
            "title": source.title,
            "published_on": source.published_on.isoformat(),
            "quote": source.quote,
            "start": source.start,
            "end": source.end,
        }
        for source in state["sources"]
    ]
    yield Event("sources", {"sources": sources})
    yield Event(
        "finish",
        {
            "outcome": state["outcome"],
            "routes": state["routes"],
            "language": state["plan"].language,
            "answer": state["text"],
            "tools": [_logged(result) for result in state.get("found", [])],
            "sources": sources,
            "note": state.get("note"),
            "understood": understood(state),
            "calls": run.calls,
            "tokens": run.tokens,
            "model_seconds": round(run.model_seconds, 3),
            "seconds": round(time.perf_counter() - run.started, 3),
        },
    )


def _logged(result: tools.Result) -> dict:
    args = {
        key: value.isoformat() if isinstance(value, dt.date) else value
        for key, value in result.args.items()
    }
    status = result.missing or "found"
    return {"tool": result.tool, "status": status, "args": args, "result": result.data}
