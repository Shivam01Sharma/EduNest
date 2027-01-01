"use client";

import { useRouter } from "next/navigation";
import { useRef, useState, useTransition } from "react";
import { shortDate } from "@/lib/dates";
import { counted, readers } from "@/lib/school";
import type { FullNotice, IndexStatus } from "@/lib/types";
import { Check, Flag, Turn } from "./icons";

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

/** Notices, newest first. With an index the reader is an admin, who also sees its status and can delete. */
export function NoticeBoard({
  notices,
  places,
  index,
}: {
  notices: FullNotice[];
  places: Record<number, string>;
  index?: Record<number, IndexStatus>;
}) {
  const [deleting, setDeleting] = useState<FullNotice | null>(null);
  const newer = new Map(notices.flatMap((one) => (one.replaces_id ? [[one.replaces_id, one]] : [])));
  const title = new Map(notices.map((one) => [one.id, one.title]));
  return (
    <>
      <ul>
        {notices.map((notice) => {
          const status = index?.[notice.id];
          const replacement = newer.get(notice.id);
          return (
            <li key={notice.id} className="border-b border-rule">
              <details className="group">
                <summary className="grid list-none grid-cols-[1fr_auto] gap-x-6 gap-y-1 py-4 hover:bg-wash sm:px-3 [&::-webkit-details-marker]:hidden">
                  <span className="text-lg font-medium group-open:font-serif group-open:text-2xl">{notice.title}</span>
                  <span className="pt-1 text-right font-mono text-sm text-soft">{shortDate(notice.published_on)}</span>
                  <span className="col-span-2 flex flex-wrap items-center gap-x-5 gap-y-1 text-sm text-soft">
                    {readers(notice.audience, notice.class_id ? places[notice.class_id] : undefined)}
                    {status && <Status index={status} />}
                    {!index && replacement && <span className="font-medium text-ink">Replaced by a newer notice</span>}
                  </span>
                </summary>
                <div className="border-l-2 border-margin pb-6 pl-5 sm:ml-3 sm:pl-8">
                  <p className="max-w-3xl pt-2 leading-8 whitespace-pre-line">{notice.body}</p>
                  {replacement && (
                    <p className="mt-4 max-w-3xl bg-wash px-4 py-3">
                      No longer valid. The newer notice is “{replacement.title}”.
                    </p>
                  )}
                  {notice.replaces_id !== null && title.has(notice.replaces_id) && (
                    <p className="mt-4 text-sm text-soft">Replaces “{title.get(notice.replaces_id)}”.</p>
                  )}
                  {index && (
                    <button
                      type="button"
                      onClick={() => setDeleting(notice)}
                      className="mt-4 min-h-11 border border-brick px-4 font-medium text-brick hover:bg-brick hover:text-on-brick"
                    >
                      Delete this notice
                    </button>
                  )}
                </div>
              </details>
            </li>
          );
        })}
      </ul>
      {deleting && (
        <DeleteNotice
          notice={deleting}
          older={deleting.replaces_id === null ? undefined : title.get(deleting.replaces_id)}
          onClose={() => setDeleting(null)}
        />
      )}
    </>
  );
}

function DeleteNotice({ notice, older, onClose }: { notice: FullNotice; older?: string; onClose: () => void }) {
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
          setProblem(response.status === 401 ? "Your session has ended. Sign in again." : "The notice was not deleted. Please try again.");
          return;
        }
        dialog.current?.close();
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
      className="m-auto w-[min(32rem,calc(100vw-2rem))] border-l-4 border-brick bg-sheet p-6 text-ink sm:p-8"
    >
      <h2 id="delete-title" className="text-2xl">Delete “{notice.title}”?</h2>
      <p className="mt-3 leading-7">
        It disappears for everyone, and the assistant can no longer answer from it. This cannot be undone.
        {older && ` The older notice “${older}” becomes valid again.`}
      </p>
      {problem && <p role="alert" className="mt-4 bg-wash px-4 py-3">{problem}</p>}
      <div className="mt-6 flex flex-wrap gap-3">
        <button type="button" disabled={working} onClick={remove} className="min-h-11 bg-brick px-5 font-medium text-on-brick disabled:opacity-60">
          {working ? "Deleting" : "Delete"}
        </button>
        <button type="button" onClick={() => dialog.current?.close()} className="min-h-11 border border-ink px-5 font-medium">
          Keep it
        </button>
      </div>
    </dialog>
  );
}
