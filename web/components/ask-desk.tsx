"use client";

import { useEffect, useRef, useState } from "react";
import { eventReader } from "@/lib/events";
import type { Outcome, Role, Route, SavedMessage, Source, ToolUse } from "@/lib/types";
import { Arrow } from "./icons";
import { RecordCard } from "./record-card";
import { RouteRibbon } from "./route-ribbon";
import { SourceStamp } from "./source-stamp";

type Turn = {
  question: string;
  routes: Route[];
  tools: ToolUse[];
  text: string;
  sources: Source[];
  outcome: Outcome | null;
  state: "working" | "done" | "stopped" | "failed" | "saved";
  problem?: string;
  ended?: boolean;
};

const LIMIT = 500;
const blank = { routes: [], tools: [], text: "", sources: [], outcome: null };

function doing(turn: Turn): string {
  if (turn.routes.length === 0) return "Choosing where to look";
  return turn.routes.includes("notices") ? "Checking the sentence in the notice" : "Writing from the record";
}

export function AskDesk({
  role,
  ideas,
  draft,
  chatId,
  saved,
}: {
  role: Role;
  ideas: string[];
  draft: string;
  chatId: number | null;
  saved: SavedMessage[];
}) {
  const [turns, setTurns] = useState<Turn[]>(() =>
    saved.map((one) => ({
      ...blank,
      question: one.question,
      text: one.answer,
      outcome: one.outcome,
      state: "saved",
    })),
  );
  const [text, setText] = useState(draft);
  const chat = useRef(chatId);
  const stop = useRef<AbortController | null>(null);
  const box = useRef<HTMLTextAreaElement>(null);
  const end = useRef<HTMLDivElement>(null);
  const working = turns.at(-1)?.state === "working";

  useEffect(() => () => stop.current?.abort(), []);
  useEffect(() => {
    if (turns.length > 0) end.current?.scrollIntoView({ block: "end" });
  }, [turns]);

  function change(edit: (turn: Turn) => Partial<Turn>) {
    setTurns((all) => all.map((turn, at) => (at === all.length - 1 ? { ...turn, ...edit(turn) } : turn)));
  }

  function take(kind: string, data: unknown) {
    if (kind === "route") change(() => ({ routes: (data as { routes: Route[] }).routes }));
    if (kind === "tool") change((turn) => ({ tools: [...turn.tools, data as ToolUse] }));
    if (kind === "answer") change((turn) => ({ text: turn.text + (data as { text: string }).text }));
    if (kind === "sources") change(() => ({ sources: (data as { sources: Source[] }).sources }));
    if (kind === "error") change(() => ({ state: "failed", problem: (data as { message: string }).message }));
    if (kind === "finish") {
      const done = data as { outcome: Outcome; chat_id: number };
      chat.current = done.chat_id;
      window.history.replaceState(null, "", `/ask?chat=${done.chat_id}`);
      change(() => ({ state: "done", outcome: done.outcome }));
    }
  }

  async function ask(question: string) {
    question = question.trim();
    if (!question || working) return;
    const control = new AbortController();
    stop.current = control;
    setText("");
    setTurns((all) => [
      ...all.filter((turn) => turn.state !== "failed" || turn.question !== question),
      { ...blank, question, state: "working" },
    ]);
    let finished = false;
    try {
      const response = await fetch("/api/assistant", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ question, ...(chat.current !== null && { chat_id: chat.current }) }),
        signal: control.signal,
      });
      if (!response.ok || !response.body) {
        const ended = response.status === 401;
        const problem = ended
          ? "Your session has ended."
          : response.status === 404
            ? "This conversation no longer exists. Start a new one."
            : response.status === 503
              ? "The assistant is not available right now."
              : "The assistant did not answer. Please try again.";
        change(() => ({ state: "failed", problem, ended }));
        return;
      }
      const read = eventReader();
      const decoder = new TextDecoder();
      const reader = response.body.getReader();
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        for (const event of read(decoder.decode(value, { stream: true }))) {
          finished ||= event.kind === "finish" || event.kind === "error";
          take(event.kind, event.data);
        }
      }
      if (!finished) change(() => ({ state: "failed", problem: "The answer was cut off. Please try again." }));
    } catch {
      if (control.signal.aborted) change(() => ({ state: "stopped" }));
      else change(() => ({ state: "failed", problem: "No connection to the school. Please try again." }));
    }
  }

  function startAgain() {
    stop.current?.abort();
    chat.current = null;
    setTurns([]);
    window.history.replaceState(null, "", "/ask");
    box.current?.focus();
  }

  return (
    <main id="main" className="flex min-h-[calc(100dvh-6.5rem)] min-w-0 flex-col lg:h-dvh lg:min-h-0">
      <div className="flex-1 lg:overflow-y-auto">
        <div className="flex min-h-full">
          <div aria-hidden="true" className="w-4 shrink-0 border-r-2 border-margin sm:w-16 xl:w-28" />
          <div className="w-full max-w-3xl min-w-0 px-4 py-8 sm:px-10 lg:py-12">
            <div className="flex items-baseline justify-between gap-4">
              <h1 className="text-4xl sm:text-5xl">Ask</h1>
              {turns.length > 0 && (
                <button
                  type="button"
                  onClick={startAgain}
                  className="min-h-11 text-sm font-medium underline decoration-marigold decoration-2 underline-offset-4"
                >
                  New conversation
                </button>
              )}
            </div>
            {turns.length === 0 && (
              <div className="mt-4">
                <p className="text-lg leading-8">
                  {role === "parent"
                    ? "Ask about your children’s attendance, results and timetable, or anything in the school’s notices."
                    : "Ask about your students’ records and risk signals, or anything in the school’s notices."}{" "}
                  English and Hinglish both work.
                </p>
                <h2 className="mt-12 text-xl">Try one of these</h2>
                <ul className="mt-3 border-t border-ink">
                  {ideas.map((idea) => (
                    <li key={idea} className="border-b border-rule">
                      <button
                        type="button"
                        onClick={() => ask(idea)}
                        className="group flex min-h-14 w-full items-center justify-between gap-4 py-3 text-left hover:bg-wash sm:px-3"
                      >
                        {idea}
                        <Arrow className="size-5 transition-transform group-hover:translate-x-1" />
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <ol className="divide-y divide-rule">
              {turns.map((turn, at) => (
                <li key={at} className="py-8">
                  <h2 className="text-2xl leading-9 sm:text-[1.75rem]">{turn.question}</h2>
                  <Answer turn={turn} role={role} again={() => ask(turn.question)} />
                </li>
              ))}
            </ol>
            <div ref={end} />
          </div>
        </div>
      </div>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void ask(text);
        }}
        className="sticky bottom-0 flex border-t border-ink bg-sheet"
      >
        <div aria-hidden="true" className="w-4 shrink-0 border-r-2 border-margin sm:w-16 xl:w-28" />
        <div className="w-full max-w-3xl px-4 py-3 sm:px-10">
          <div className="flex items-end gap-3">
            <label htmlFor="question" className="sr-only">
              Your question
            </label>
            <textarea
              id="question"
              ref={box}
              rows={1}
              value={text}
              maxLength={LIMIT}
              placeholder="Write your question"
              onChange={(event) => setText(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault();
                  void ask(text);
                }
              }}
              className="field-sizing-content max-h-40 min-h-12 flex-1 resize-none border-b-2 border-edge bg-transparent py-2.5 text-lg placeholder:text-soft focus:border-ink focus:shadow-none focus:outline-none"
            />
            {working ? (
              <button
                type="button"
                onClick={() => stop.current?.abort()}
                className="h-12 border border-ink px-5 font-medium"
              >
                Stop
              </button>
            ) : (
              <button
                type="submit"
                disabled={!text.trim()}
                className="h-12 bg-ink px-5 font-medium text-paper disabled:bg-rule disabled:text-soft"
              >
                Ask
              </button>
            )}
          </div>
          <p className="mt-2 flex justify-between gap-4 text-xs text-soft">
            <span>AI can be wrong. Open the stamp or the record to check.</span>
            {text.length > LIMIT - 100 && (
              <span className="font-mono">
                {text.length}/{LIMIT}
              </span>
            )}
          </p>
        </div>
      </form>
    </main>
  );
}

function Answer({ turn, role, again }: { turn: Turn; role: Role; again: () => void }) {
  const { state, routes, text } = turn;
  return (
    <div className="mt-5">
      {state !== "saved" && (routes.length > 0 || state === "working") && (
        <RouteRibbon routes={routes} role={role} waiting={routes.length === 0} />
      )}
      <div aria-live="polite" aria-busy={state === "working"}>
        {state === "working" && !text && (
          <p className="mt-5 text-soft motion-safe:animate-pulse">{doing(turn)}</p>
        )}
        {text && (
          <p className="mt-5 text-lg leading-8 whitespace-pre-line">
            {turn.outcome === "not_found" && <strong className="font-semibold">Not found. </strong>}
            {text}
          </p>
        )}
        {state === "stopped" && <p className="mt-4 text-soft">You stopped this answer.</p>}
      </div>
      {state === "failed" && (
        <div role="alert" className="mt-5 border-l-4 border-marigold bg-wash px-4 py-3">
          <p>{turn.problem}</p>
          {turn.ended ? (
            // A full page load, so that nothing of the old session stays on the screen.
            // eslint-disable-next-line @next/next/no-html-link-for-pages
            <a href="/?ended=1#sign-in" className="inline-flex min-h-11 items-center font-medium underline underline-offset-4">
              Sign in again
            </a>
          ) : (
            <button type="button" onClick={again} className="min-h-11 font-medium underline underline-offset-4">
              Try again
            </button>
          )}
        </div>
      )}
      {turn.sources.length > 0 && (
        <div className="mt-6 flex flex-wrap gap-4">
          {turn.sources.map((source) => (
            <SourceStamp key={`${source.notice_id}-${source.start}`} source={source} />
          ))}
        </div>
      )}
      {(state === "done" || state === "stopped") && turn.tools.length > 0 && (
        <div className="mt-6">
          {turn.tools.map((use, at) => (
            <RecordCard key={at} use={use} />
          ))}
        </div>
      )}
      {state === "saved" && turn.outcome === "answer" && (
        <p className="mt-3 text-sm text-soft">
          Stamps and records are not kept with old answers. Ask again to see them.
        </p>
      )}
    </div>
  );
}
