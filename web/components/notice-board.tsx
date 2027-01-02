"use client";

import { useRouter } from "next/navigation";
import { useRef, useState, useTransition } from "react";
import { shortDate } from "@/lib/dates";
import { counted, readers } from "@/lib/school";
import type { FullNotice, IndexStatus } from "@/lib/types";
import { Empty } from "./empty";
import { SearchField, Toast } from "./form";
import { Check, Flag, Turn } from "./icons";
import { Panel } from "./side-panel";

const tag = "inline-flex items-center gap-1.5 font-mono text-xs";

function Status({ index }: { index: IndexStatus }) {
  if (index.parts === 0) {
    return <span className={`${tag} bg-marigold px-2 py-1 text-navy`}><Flag className="size-3.5" />Not indexed</span>;
  }
  if (index.replaced_by !== null) {
    return <span className={`${tag} text-soft`}><Turn className="size-3.5" />Replaced, not used</span>;
  }
  return <span className={`${tag} text-leaf`}><Check className="size-3.5" />Indexed, {counted(index.parts, "part")}</span>;
}

const FIRST = 12; // the newest takes four places, so the last row is full

/** The board: pinned sheets, the newest largest. With an index the reader is an admin, who can also delete. */
export function NoticeBoard({
  notices,
  places,
  index,
}: {
  notices: FullNotice[];
  places: Record<number, string>;
  index?: Record<number, IndexStatus>;
}) {
  const [find, setFind] = useState("");
  const [all, setAll] = useState(false);
  const [reading, setReading] = useState<FullNotice | null>(null);
  const [deleting, setDeleting] = useState<FullNotice | null>(null);
  const [gone, setGone] = useState<string | null>(null);
  const newer = new Map(notices.flatMap((one) => (one.replaces_id ? [[one.replaces_id, one]] : [])));
  const title = new Map(notices.map((one) => [one.id, one.title]));
  const forWhom = (one: FullNotice) => readers(one.audience, one.class_id ? places[one.class_id] : undefined);
  const wanted = find.trim().toLowerCase();
  const found = notices.filter((one) => `${one.title} ${one.body} ${forWhom(one)}`.toLowerCase().includes(wanted));
  const shown = all ? found : found.slice(0, FIRST);
  return (
    <>
      <div className="mb-5 flex flex-wrap items-end justify-between gap-4">
        <SearchField label="Find a notice by any word" value={find} onChange={setFind} />
        <p role="status" className="pb-2.5 font-mono text-sm text-soft">
          {wanted ? `${found.length} of ${notices.length}` : counted(notices.length, "notice")}
        </p>
      </div>
      {found.length === 0 ? (
        <Empty art="board" title={wanted ? "No notice says that" : "An empty board"}>
          {wanted ? "Try a shorter word, or look under another group of readers." : index ? "Add the first notice above." : "The school has not sent any notices yet."}
        </Empty>
      ) : (
        <ul className="felt grid grid-flow-dense gap-5 rounded-lg border-[0.625rem] border-[#c5d5d9] dark:border-[#35505a] p-4 sm:grid-cols-2 sm:p-7 lg:grid-cols-3">
          {shown.map((notice, at) => {
            const status = index?.[notice.id];
            const old = newer.has(notice.id);
            const first = at === 0;
            return (
              <li key={notice.id} style={{ "--i": at } as React.CSSProperties} className={`animate-arrive ${first ? "sm:col-span-2 lg:row-span-2" : ""}`}>
                <button
                  type="button"
                  onClick={() => setReading(notice)}
                  className={`sheet relative flex size-full flex-col rounded-sm p-5 pt-9 text-left transition-[rotate,translate,box-shadow] duration-150 hover:-translate-y-1 hover:rotate-0 hover:shadow-xl ${first ? "min-h-64 sm:p-9 sm:pt-12" : "min-h-44"} ${["", "sm:-rotate-[0.6deg]", "sm:rotate-[0.5deg]"][at % 3]}`}
                >
                  <span aria-hidden="true" className={`absolute top-3 left-1/2 size-4 -translate-x-1/2 rounded-full shadow-md ring-1 ring-navy/40 ${notice.audience === "all" ? "bg-marigold" : "bg-royal"}`} />
                  <span className="font-mono text-xs text-soft">{first && !wanted && "Newest · "}{shortDate(notice.published_on)}</span>
                  <span className={`mt-1.5 block font-serif ${first ? "text-3xl sm:text-5xl sm:leading-[1.1]" : "text-xl leading-7"}`}>{notice.title}</span>
                  {first && <span className="mt-5 line-clamp-4 block max-w-xl text-lg leading-8">{notice.body}</span>}
                  <span className="mt-auto flex flex-wrap items-center gap-x-4 gap-y-1 pt-4 text-sm text-soft">
                    {forWhom(notice)}
                    {status && <Status index={status} />}
                    {!index && old && <span className="font-medium text-ink">Replaced by a newer notice</span>}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
      {found.length > shown.length && (
        <button type="button" onClick={() => setAll(true)} className="button-quiet mt-5">Show the other {found.length - shown.length}</button>
      )}
      {reading && (
        <Panel name={`Notice: ${reading.title}`} onClose={() => setReading(null)}>
          <p className="pr-12 font-mono text-sm text-soft">{shortDate(reading.published_on)} · {forWhom(reading)}</p>
          <h2 className="mt-2 border-b border-rule pb-5 text-3xl">{reading.title}</h2>
          {newer.has(reading.id) && (
            <p className="mt-5 rounded-md border border-marigold bg-wash px-4 py-3">
              No longer valid. The newer notice is “{newer.get(reading.id)!.title}”.
            </p>
          )}
          <p className="mt-5 text-[1.0625rem] leading-8 whitespace-pre-line">{reading.body}</p>
          {reading.replaces_id !== null && title.has(reading.replaces_id) && (
            <p className="mt-5 text-sm text-soft">Replaces “{title.get(reading.replaces_id)}”.</p>
          )}
          {index?.[reading.id] && (
            <div className="mt-8 flex flex-wrap items-center justify-between gap-4 border-t border-rule pt-5">
              <Status index={index[reading.id]!} />
              <button
                type="button"
                onClick={() => setDeleting(reading)}
                className="min-h-11 rounded-md border border-brick px-4 font-medium text-brick transition-colors hover:bg-brick hover:text-on-brick"
              >
                Delete this notice
              </button>
            </div>
          )}
        </Panel>
      )}
      {deleting && (
        <DeleteNotice
          notice={deleting}
          older={deleting.replaces_id === null ? undefined : title.get(deleting.replaces_id)}
          onClose={() => setDeleting(null)}
          onDone={() => {
            setReading(null);
            setGone(`“${deleting.title}” is deleted.`);
          }}
        />
      )}
      <Toast>{gone}</Toast>
    </>
  );
}

function DeleteNotice({ notice, older, onClose, onDone }: { notice: FullNotice; older?: string; onClose: () => void; onDone: () => void }) {
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement | null>(null);
  const [problem, setProblem] = useState("");
  const [working, start] = useTransition();

  function remove() {
    setProblem("");
    start(async () => {
      try {
        const response = await fetch(`/api/notices/${notice.id}`, { method: "DELETE" });
        // 404: someone else has already deleted it, which is what was wanted.
        if (!response.ok && response.status !== 404) {
          setProblem(response.status === 401 ? "Your session has ended. Log in again." : "The notice was not deleted. Please try again.");
          return;
        }
        dialog.current?.close();
        onDone();
        router.refresh();
      } catch {
        setProblem("No connection to the school. Please try again.");
      }
    });
  }

  return (
    <dialog
      ref={(element) => {
        dialog.current = element;
        if (element && !element.open) element.showModal();
      }}
      onClose={onClose}
      aria-labelledby="delete-title"
      className="m-auto w-[min(32rem,calc(100vw-2rem))] animate-settle rounded-lg border-t-4 border-brick bg-sheet p-6 text-ink sm:p-8"
    >
      <h2 id="delete-title" className="text-2xl">Delete “{notice.title}”?</h2>
      <p className="mt-3 leading-7">
        It disappears for everyone, and the assistant can no longer answer from it. This cannot be undone.
        {older && ` The older notice “${older}” becomes valid again.`}
      </p>
      {problem && <p role="alert" className="mt-4 bg-wash px-4 py-3">{problem}</p>}
      <div className="mt-6 flex flex-wrap gap-3">
        <button type="button" disabled={working} onClick={remove} className="min-h-11 rounded-md bg-brick px-5 font-medium text-on-brick disabled:opacity-60">
          {working ? "Deleting" : "Delete"}
        </button>
        <button type="button" onClick={() => dialog.current?.close()} className="button-quiet px-5 text-base">
          Keep it
        </button>
      </div>
    </dialog>
  );
}
