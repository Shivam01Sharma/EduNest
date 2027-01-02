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
  const top = useRef<HTMLFormElement>(null);
  const working = turns.at(-1)?.state === "working";

  useEffect(() => () => stop.current?.abort(), []);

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
    top.current?.scrollIntoView({ block: "start" }); // the newest answer lies right under the question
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
    <main id="main" className="min-h-dvh min-w-0 bg-accent-wash">
      <div className="mx-auto max-w-4xl px-4 pt-8 pb-20 sm:px-10 lg:pt-12">
        <div className="flex items-end justify-between gap-4">
          <div className="pb-5">
            <h1 className="text-4xl sm:text-5xl">Ask</h1>
            <p className="mt-2 max-w-xl leading-7">
              {role === "parent"
                ? "Your children’s attendance, results and timetable, or anything in the school’s notices."
                : "Your students’ records and risk signals, or anything in the school’s notices."}{" "}
              English and Hinglish both work.
            </p>
          </div>
          <Lamp on={working} />
        </div>

        <form
          ref={top}
          onSubmit={(event) => {
            event.preventDefault();
            void ask(text);
          }}
          className="sheet relative scroll-mt-4 p-4 sm:p-5"
        >
          <div className="flex items-end gap-3">
            <label htmlFor="question" className="sr-only">Your question</label>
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
              className="field-sizing-content max-h-40 min-h-12 min-w-0 flex-1 resize-none border-b-2 border-edge bg-transparent py-2 font-serif text-xl placeholder:text-soft focus:border-accent focus:shadow-none focus:outline-none sm:text-2xl"
            />
            {working ? (
              <button type="button" onClick={() => stop.current?.abort()} className="button-quiet min-h-12 px-5 text-base">Stop</button>
            ) : (
              <button type="submit" disabled={!text.trim()} className="button min-h-12 disabled:bg-rule disabled:text-soft disabled:shadow-none">Ask</button>
            )}
          </div>
          <p className="mt-3 flex justify-between gap-4 text-xs text-soft">
            <span>AI can be wrong. Open the stamp or the record to check.</span>
            {text.length > LIMIT - 100 && <span className="font-mono">{text.length}/{LIMIT}</span>}
          </p>
        </form>

        {turns.length === 0 ? (
          <section aria-labelledby="ideas" className="mt-10">
            <h2 id="ideas" className="text-2xl">Try one of these</h2>
            <ul className="mt-4 grid gap-4 sm:grid-cols-2">
              {ideas.map((idea, at) => (
                <li key={idea} style={{ "--i": at } as React.CSSProperties} className="animate-arrive">
                  <button
                    type="button"
                    onClick={() => ask(idea)}
                    className="group sheet flex size-full min-h-28 flex-col justify-between gap-4 border-l-4 border-l-accent p-4 text-left transition-[translate,box-shadow] duration-150 hover:-translate-y-0.5"
                  >
                    <span className="text-lg leading-7">{idea}</span>
                    <Arrow className="size-5 self-end text-accent transition-transform group-hover:translate-x-1" />
                  </button>
                </li>
              ))}
            </ul>
          </section>
        ) : (
          <>
            <ol reversed className="mt-8 space-y-6">
              {turns.map((turn, at) => ({ turn, at })).reverse().map(({ turn, at }) => (
                <li key={at} className="sheet flex animate-arrive overflow-hidden">
                  <div aria-hidden="true" className="w-4 shrink-0 border-r-2 border-margin sm:w-12" />
                  <div className="min-w-0 flex-1 px-4 py-6 sm:px-8 sm:py-8">
                    <h2 className="text-2xl leading-9 sm:text-[1.75rem]">{turn.question}</h2>
                    <Answer turn={turn} role={role} again={() => ask(turn.question)} />
                  </div>
                </li>
              ))}
            </ol>
            <button type="button" onClick={startAgain} className="button-quiet mt-6 bg-sheet">New conversation</button>
          </>
        )}
      </div>
    </main>
  );
}

/** The lamp on the desk. It shines while an answer is being prepared. */
function Lamp({ on }: { on: boolean }) {
  return (
    <svg viewBox="0 0 150 120" aria-hidden="true" className="w-28 shrink-0 max-sm:hidden sm:w-40" fill="none" stroke="var(--ink)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M40 46 12 118h80L66 46Z" fill="var(--marigold)" stroke="none" className={`transition-opacity duration-300 ${on ? "opacity-45" : "opacity-15"}`} />
      <path d="M28 50c2-18 12-28 26-30l20 20c-8 8-28 14-46 10Z" fill="var(--accent)" />
      <path d="M64 30 98 14l14 42-8 52M84 118h40c0-7-8-10-20-10s-20 3-20 10Z" />
      <path d="M84 118h40c0-7-8-10-20-10s-20 3-20 10Z" fill="var(--sheet)" />
      <path d="M10 118V108c8-3 16-2 22 2 6-4 14-5 22-2v10Z" fill="var(--sheet)" />
      <path d="M32 110v8" />
    </svg>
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
        <div role="alert" className="mt-5 rounded-md border border-marigold bg-wash px-4 py-3">
          <p>{turn.problem}</p>
          {turn.ended ? (
            // A full page load, so that nothing of the old session stays on the screen.
            <a href="/login?ended=1" className="inline-flex min-h-11 items-center font-medium underline underline-offset-4">
              Log in again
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
