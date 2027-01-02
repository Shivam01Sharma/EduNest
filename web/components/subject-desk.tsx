"use client";

import { useState, useTransition } from "react";
import { saveDepartment, saveSubject } from "@/app/school-actions";
import { counted } from "@/lib/school";
import type { Department, Subject } from "@/lib/types";
import { Empty } from "./empty";
import { Field, Problem, Toast } from "./form";
import { Plus } from "./icons";
import { Panel } from "./side-panel";

type Open = { what: "subject"; row: Subject | null; department?: number } | { what: "department"; row: Department | null };

/** Departments as folders, with their subjects as labels inside. */
export function SubjectDesk({ subjects, departments, teachers }: { subjects: Subject[]; departments: Department[]; teachers: { id: number; name: string }[] }) {
  const [open, setOpen] = useState<Open | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [working, start] = useTransition();
  const show = (next: Open) => { setProblem(null); setOpen(next); };
  const cloth = (subject: Subject) => subjects.indexOf(subject) % 8;

  function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const name = String(form.get("name")).trim();
    const code = String(form.get("code") ?? "").trim().toUpperCase();
    if (!name) return setProblem("Write a name.");
    if (open!.what === "subject" && !/^[A-Z0-9]{2,10}$/.test(code)) return setProblem("Write a short code with 2 to 10 letters or digits, like MAT.");
    setProblem(null);
    start(async () => {
      const answer = await (open!.what === "subject"
        ? saveSubject(open!.row?.id ?? null, { code, name, department_id: Number(form.get("department")) || null })
        : saveDepartment(open!.row?.id ?? null, { name, head_id: Number(form.get("head")) || null }));
      if (answer.problem !== undefined) return setProblem(answer.problem);
      setOpen(null);
      setDone(`${name} is saved.`);
    });
  }

  const label = (subject: Subject) => (
    <li key={subject.id}>
      <button type="button" data-cloth={cloth(subject)} onClick={() => show({ what: "subject", row: subject })} className="flex min-h-11 items-center gap-2.5 rounded-md border border-rule bg-paper pr-3.5 pl-0 transition-colors hover:border-accent hover:bg-accent-wash">
        <span aria-hidden="true" className="h-11 w-2 rounded-l-md bg-(--cloth)" />
        {subject.name}
        <span className="font-mono text-xs text-soft">{subject.code}</span>
        <span className="sr-only">, change</span>
      </button>
    </li>
  );
  const loose = subjects.filter((one) => one.department_id === null);
  const title = open && `${open.row ? "Change" : "Add"} ${open.what === "subject" ? "a subject" : "a department"}`.replace(/^Change a \w+$/, `Change ${open.row?.name}`);
  return (
    <>
      <div className="mb-6 flex flex-wrap justify-end gap-3">
        <button type="button" className="button-quiet" onClick={() => show({ what: "department", row: null })}>Add a department</button>
        <button type="button" className="button" onClick={() => show({ what: "subject", row: null })}><Plus className="size-5" />Add a subject</button>
      </div>
      {subjects.length + departments.length === 0 ? (
        <Empty art="register" title="No subjects yet">Add the first subject, such as English. Departments can come later.</Empty>
      ) : (
        <div className="space-y-5">
          {departments.map((one) => {
            const own = subjects.filter((subject) => subject.department_id === one.id);
            return (
              <section key={one.id} aria-labelledby={`d${one.id}`} className="sheet grid gap-5 p-5 sm:p-6 lg:grid-cols-[18rem_minmax(0,1fr)]">
                <div>
                  <h2 id={`d${one.id}`} className="text-2xl">{one.name}</h2>
                  <p className="mt-1 leading-6 text-soft">Head: <span className="font-medium text-ink">{teachers.find((each) => each.id === one.head_id)?.name ?? "not chosen yet"}</span></p>
                  <button type="button" className="link min-h-11" onClick={() => show({ what: "department", row: one })}>Change<span className="sr-only"> {one.name}</span></button>
                </div>
                <div className="lg:border-l-2 lg:border-margin lg:pl-6">
                  {own.length ? <ul aria-label={`Subjects of ${one.name}`} className="flex flex-wrap gap-3">{own.map(label)}</ul> : <p className="text-soft">No subject belongs to it yet.</p>}
                </div>
              </section>
            );
          })}
          {loose.length > 0 && (
            <section aria-labelledby="loose" className="sheet p-5 sm:p-6">
              <h2 id="loose" className="text-2xl">Without a department</h2>
              <p className="mt-1 mb-4 text-soft">{counted(loose.length, "subject")}. No head can read their marks.</p>
              <ul className="flex flex-wrap gap-3">{loose.map(label)}</ul>
            </section>
          )}
        </div>
      )}
      {open && (
        <Panel name={title!} onClose={() => setOpen(null)}>
          <h2 className="pr-12 text-3xl">{title}</h2>
          <form onSubmit={save} className="mt-6 space-y-5">
            <Field label="Name">{(own) => <input {...own} name="name" defaultValue={open.row?.name} maxLength={80} autoComplete="off" />}</Field>
            {open.what === "subject" ? (
              <>
                <Field label="Short code" hint="Like ENG or MAT.">{(own) => <input {...own} name="code" defaultValue={open.row?.code} maxLength={10} autoComplete="off" />}</Field>
                <Field label="Department">
                  {(own) => <select {...own} name="department" defaultValue={open.row?.department_id ?? ""}><option value="">None</option>{departments.map((one) => <option key={one.id} value={one.id}>{one.name}</option>)}</select>}
                </Field>
              </>
            ) : (
              <Field label="Head of department" hint="Reads the classes and marks of these subjects. Gets no risk scores through this.">
                {(own) => <select {...own} name="head" defaultValue={open.row?.head_id ?? ""}><option value="">Choose later</option>{teachers.map((one) => <option key={one.id} value={one.id}>{one.name}</option>)}</select>}
              </Field>
            )}
            <Problem>{problem}</Problem>
            <button disabled={working} className="button disabled:opacity-60">{working ? "Saving" : "Save"}</button>
          </form>
        </Panel>
      )}
      <Toast>{done}</Toast>
    </>
  );
}
