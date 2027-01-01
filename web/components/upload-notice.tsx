"use client";

import { useRouter } from "next/navigation";
import { useRef, useState, useTransition } from "react";
import type { Audience, FullNotice } from "@/lib/types";

const MAX_BYTES = 2 * 1024 * 1024;
const field = "mt-1 h-11 w-full border-b-2 border-edge bg-transparent";

type Message = { good: boolean; text: string };

export function UploadNotice({
  classes,
  current,
}: {
  classes: { id: number; name: string }[];
  current: Pick<FullNotice, "id" | "title" | "audience" | "class_id">[];
}) {
  const router = useRouter();
  const form = useRef<HTMLFormElement>(null);
  const [audience, setAudience] = useState<Audience>("all");
  const [place, setPlace] = useState("");
  const [message, setMessage] = useState<Message | null>(null);
  const [open, setOpen] = useState(false);
  const [working, start] = useTransition();
  // The API accepts a replacement only for the same readers.
  const replaceable = current.filter(
    (one) => one.audience === audience && String(one.class_id ?? "") === place,
  );

  function send(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const file = data.get("file") as File;
    const title = String(data.get("title")).trim();
    for (const name of ["class_id", "replaces_id"]) if (!data.get(name)) data.delete(name);
    if (!/\.(txt|pdf)$/i.test(file.name)) return setMessage({ good: false, text: "Choose a .txt or .pdf file." });
    if (file.size > MAX_BYTES) return setMessage({ good: false, text: "The file is larger than 2 MB." });
    setMessage(null);
    start(async () => {
      try {
        const response = await fetch("/api/notices/upload", { method: "POST", body: data });
        if (!response.ok) {
          const { detail } = (await response.json().catch(() => ({}))) as { detail?: unknown };
          setMessage({
            good: false,
            text:
              response.status === 401
                ? "Your session has ended. Sign in again."
                : typeof detail === "string"
                  ? `${detail}.`
                  : "The notice was not saved. Please try again.",
          });
          return;
        }
        setMessage({ good: true, text: `“${title}” is published and indexed. The assistant can use it now.` });
        form.current?.reset();
        setAudience("all");
        setPlace("");
        router.refresh();
      } catch {
        setMessage({ good: false, text: "No connection to the school. Please try again." });
      }
    });
  }

  return (
    <details className="mt-8 border-y border-ink" open={open} onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary className="min-h-14 py-4 font-serif text-xl font-medium marker:text-marigold">Add a notice</summary>
      <form ref={form} onSubmit={send} className="grid gap-x-10 gap-y-5 pt-2 pb-8 sm:grid-cols-2">
        <label className="sm:col-span-2">
          <span className="text-sm text-soft">Title</span>
          <input name="title" required maxLength={200} className={field} />
        </label>
        <label>
          <span className="text-sm text-soft">Who may read it</span>
          <select name="audience" value={audience} onChange={(event) => setAudience(event.target.value as Audience)} className={`${field} bg-paper`}>
            <option value="all">Parents and teachers</option>
            <option value="parents">Parents only</option>
            <option value="teachers">Teachers only</option>
          </select>
        </label>
        <label>
          <span className="text-sm text-soft">Class</span>
          <select name="class_id" value={place} onChange={(event) => setPlace(event.target.value)} className={`${field} bg-paper`}>
            <option value="">Whole school</option>
            {classes.map((one) => (
              <option key={one.id} value={one.id}>{one.name}</option>
            ))}
          </select>
        </label>
        <label>
          <span className="text-sm text-soft">Replaces an older notice for the same readers</span>
          <select name="replaces_id" key={`${audience} ${place}`} className={`${field} bg-paper`}>
            <option value="">No, it is new</option>
            {replaceable.map((one) => (
              <option key={one.id} value={one.id}>{one.title}</option>
            ))}
          </select>
        </label>
        <label>
          <span className="text-sm text-soft">File: .txt or .pdf with real text, up to 2 MB</span>
          <input
            name="file"
            type="file"
            required
            accept=".txt,.pdf"
            className="mt-1 block h-11 w-full border-b-2 border-edge text-sm file:mr-4 file:h-9 file:border file:border-solid file:border-ink file:bg-transparent file:px-4 file:font-medium"
          />
        </label>
        <div className="flex flex-wrap items-center gap-x-5 gap-y-3 sm:col-span-2">
          <button disabled={working} className="min-h-12 bg-ink px-6 font-medium text-paper disabled:opacity-60">
            {working ? "Reading and indexing" : "Publish notice"}
          </button>
          <p role="status" className={message ? `border-l-4 px-4 py-2 ${message.good ? "border-leaf" : "border-marigold bg-wash"}` : ""}>
            {message?.text}
          </p>
        </div>
      </form>
    </details>
  );
}
