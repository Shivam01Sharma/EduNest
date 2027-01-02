"use client";

import { useRouter } from "next/navigation";
import { useRef, useState, useTransition } from "react";
import type { Audience, FullNotice } from "@/lib/types";
import { Field, Toast } from "./form";
import { Paper } from "./icons";

const MAX_BYTES = 2 * 1024 * 1024;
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
  const [done, setDone] = useState<string | null>(null);
  const [problem, setProblem] = useState<{ file?: string; form?: string }>({});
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
    if (!/\.(txt|pdf)$/i.test(file.name)) return setProblem({ file: "Choose a .txt or .pdf file." });
    if (file.size > MAX_BYTES) return setProblem({ file: "The file is larger than 2 MB." });
    setProblem({});
    setDone(null);
    start(async () => {
      try {
        const response = await fetch("/api/notices/upload", { method: "POST", body: data });
        if (!response.ok) {
          const { detail } = (await response.json().catch(() => ({}))) as { detail?: unknown };
          setProblem({
            form:
              response.status === 401
                ? "Your session has ended. Log in again."
                : typeof detail === "string"
                  ? `${detail}.`
                  : "The notice was not saved. Please try again.",
          });
          return;
        }
        setDone(`“${title}” is published and indexed. The assistant can use it now.`);
        setOpen(false);
        form.current?.reset();
        setAudience("all");
        setPlace("");
        router.refresh();
      } catch {
        setProblem({ form: "No connection to the school. Please try again." });
      }
    });
  }

  return (
    <>
      <details className="sheet group" open={open} onToggle={(event) => setOpen(event.currentTarget.open)}>
        <summary className="flex min-h-16 list-none items-center gap-3 px-5 font-serif text-xl font-medium [&::-webkit-details-marker]:hidden">
          <Paper className="size-6 text-accent" />
          Add a notice
          <span aria-hidden="true" className="ml-auto font-sans text-2xl transition-transform group-open:rotate-45">+</span>
        </summary>
        <form ref={form} onSubmit={send} className="grid gap-x-8 gap-y-5 border-t border-rule px-5 pt-5 pb-7 sm:grid-cols-2">
          <Field label="Title" className="sm:col-span-2">
            {(own) => <input {...own} name="title" required maxLength={200} />}
          </Field>
          <Field label="Who may read it">
            {(own) => (
              <select {...own} name="audience" value={audience} onChange={(event) => setAudience(event.target.value as Audience)}>
                <option value="all">Parents and teachers</option>
                <option value="parents">Parents only</option>
                <option value="teachers">Teachers only</option>
              </select>
            )}
          </Field>
          <Field label="Class">
            {(own) => (
              <select {...own} name="class_id" value={place} onChange={(event) => setPlace(event.target.value)}>
                <option value="">Whole school</option>
                {classes.map((one) => <option key={one.id} value={one.id}>{one.name}</option>)}
              </select>
            )}
          </Field>
          <Field label="Replaces an older notice for the same readers">
            {(own) => (
              <select {...own} name="replaces_id" key={`${audience} ${place}`}>
                <option value="">No, it is new</option>
                {replaceable.map((one) => <option key={one.id} value={one.id}>{one.title}</option>)}
              </select>
            )}
          </Field>
          <Field label="File" hint=".txt or .pdf with real text, up to 2 MB" error={problem.file}>
            {(own) => (
              <input
                {...own}
                name="file"
                type="file"
                required
                accept=".txt,.pdf"
                className="field block py-1.5 text-sm file:mr-3 file:h-8 file:rounded file:border-0 file:bg-accent-wash file:px-3 file:font-medium file:text-ink"
              />
            )}
          </Field>
          <div className="flex flex-wrap items-center gap-x-5 gap-y-3 sm:col-span-2">
            <button disabled={working} className="button min-h-12 disabled:opacity-60">
              {working ? "Reading and indexing" : "Publish notice"}
            </button>
            {problem.form && <p role="alert" className="rounded-md border border-brick bg-brick-wash px-4 py-2.5">{problem.form}</p>}
          </div>
        </form>
      </details>
      <Toast>{done}</Toast>
    </>
  );
}
