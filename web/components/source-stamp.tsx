"use client";

import { useEffect, useRef, useState } from "react";
import { shortDate } from "@/lib/dates";
import { cut } from "@/lib/highlight";
import type { Notice, Source } from "@/lib/types";
import { Close } from "./icons";

/** A stamp that opens its notice at the exact sentence behind the answer. */
export function SourceStamp({ source, notice }: { source: Source; notice?: Notice }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="stamp animate-press -rotate-1 px-3 py-2 text-left text-link transition-[rotate,background-color] hover:rotate-0 hover:bg-wash"
      >
        <span className="block text-[0.6875rem] tracking-wider uppercase">
          Notice · {shortDate(source.published_on)}
        </span>
        <span className="mt-0.5 block text-sm font-medium">{source.title}</span>
      </button>
      {open && <NoticeSheet source={source} given={notice} onClose={() => setOpen(false)} />}
    </>
  );
}

function NoticeSheet({
  source,
  given,
  onClose,
}: {
  source: Source;
  given?: Notice;
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const mark = useRef<HTMLElement>(null);
  const [notice, setNotice] = useState<Notice | null>(given ?? null);
  const [problem, setProblem] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  useEffect(() => {
    if (given) return;
    const stop = new AbortController();
    fetch(`/api/notices/${source.notice_id}`, { signal: stop.signal })
      .then(async (response) => {
        if (response.ok) setNotice((await response.json()) as Notice);
        else if (response.status === 404) setProblem("This notice has been removed since the answer was given.");
        else setProblem("The notice could not be opened.");
      })
      .catch(() => {
        if (!stop.signal.aborted) setProblem("The notice could not be opened. Check your connection.");
      });
    return () => stop.abort();
  }, [given, source.notice_id, attempt]);

  useEffect(() => {
    mark.current?.scrollIntoView({ block: "center" });
  }, [notice]);

  const parts = notice && cut(notice.body, source);
  return (
    <dialog
      ref={dialog}
      onClose={onClose}
      onClick={(event) => event.target === dialog.current && dialog.current.close()}
      aria-label={`Notice: ${source.title}`}
      className="m-0 ml-auto h-dvh max-h-none w-full max-w-xl animate-slide bg-sheet text-ink shadow-2xl"
    >
      <div className="flex min-h-full">
        <div aria-hidden="true" className="w-8 shrink-0 border-r-2 border-margin sm:w-16" />
        <article className="min-w-0 flex-1 px-5 py-6 sm:px-8 sm:py-10">
          <div className="flex items-start justify-between gap-4">
            <p className="pt-3 font-mono text-xs text-soft">Published {shortDate(source.published_on)}</p>
            <button
              type="button"
              onClick={() => dialog.current?.close()}
              aria-label="Close the notice"
              className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-wash"
            >
              <Close className="size-5" />
            </button>
          </div>
          <h2 className="mt-2 border-b border-rule pb-5 text-3xl">{source.title}</h2>
          {problem && (
            <div role="alert" className="mt-6">
              <p>{problem}</p>
              <button
                type="button"
                onClick={() => {
                  setProblem(null);
                  setAttempt((n) => n + 1);
                }}
                className="mt-3 font-medium underline decoration-marigold decoration-2 underline-offset-4"
              >
                Try again
              </button>
            </div>
          )}
          {!notice && !problem && <p role="status" className="mt-6 text-soft">Opening the notice</p>}
          {notice && (
            <>
              <div className="mt-6 text-[1.0625rem] leading-8 whitespace-pre-line">
                {parts ? (
                  <>
                    {parts.before}
                    <mark
                      ref={mark}
                      className="bg-wash px-0.5 text-ink underline decoration-marigold decoration-2 underline-offset-4"
                    >
                      {parts.quote}
                    </mark>
                    {parts.after}
                  </>
                ) : (
                  notice.body
                )}
              </div>
              <p className="mt-8 border-t border-rule pt-4 text-sm text-soft">
                {parts
                  ? "The marked sentence is the one this answer rests on."
                  : "The notice has changed since this answer, so the sentence cannot be marked."}
              </p>
            </>
          )}
        </article>
      </div>
    </dialog>
  );
}
