"use client";

import Link from "next/link";
import { useState, useTransition } from "react";
import { changeStudent, changeUser, resetPassword, setChildren, switchPerson } from "@/app/school-actions";
import { LEVELS } from "@/lib/roles";
import type { Done, IdSlip as Slip } from "@/lib/types";
import { ChildPicker, type Pupil } from "./child-picker";
import { Field, Problem } from "./form";
import { Key } from "./icons";
import { IdSlip } from "./id-slip";
import type { Entry } from "./people-list";
import { Panel } from "./side-panel";

type Doing = "look" | "edit" | "children" | "reset" | "switch";

/** One person: what the school knows, and what the admin can do. Nobody is ever deleted here. */
export function PersonPanel({ school, person, classes, students, onDone, onClose }: {
  school: string;
  person: Entry;
  classes: { id: number; name: string }[];
  students: Pupil[];
  onDone: (words: string) => void;
  onClose: () => void;
}) {
  const [doing, setDoing] = useState<Doing>("look");
  const [problem, setProblem] = useState<string | null>(null);
  const [slip, setSlip] = useState<Slip | null>(null);
  const [children, choose] = useState(person.edit.children ?? []);
  const [working, start] = useTransition();
  const student = person.kind === "student";
  const off = person.status === "Switched off";
  const go = (to: Doing) => { setProblem(null); setDoing(to); };

  function run<T>(action: () => Promise<Done<T>>, words: string, then?: (data: T) => void) {
    setProblem(null);
    start(async () => {
      const done = await action();
      if (done.problem !== undefined) return setProblem(done.problem);
      then?.(done.data);
      setDoing("look");
      onDone(words);
    });
  }

  function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (name: string) => String(form.get(name) ?? "").trim();
    const full_name = text("full_name");
    run(
      () =>
        student
          ? changeStudent(person.id, { full_name, class_id: Number(text("class_id")), roll_no: Number(text("roll_no")) || null, admission_no: text("admission_no") })
          : changeUser(person.id, { full_name, email: text("email"), level: text("level") || null }),
      `${full_name} is saved.`,
    );
  }

  return (
    <Panel name={person.name} onClose={onClose}>
      <div className="flex items-center gap-4 pr-12">
        <span aria-hidden="true" className="grid size-16 shrink-0 place-items-center rounded-full bg-spine font-serif text-2xl text-on-panel">
          {person.name.split(" ").map((word) => word[0]).slice(0, 2).join("")}
        </span>
        <h2 className="min-w-0 text-3xl break-words">{person.name}</h2>
      </div>
      {slip && <div className="mt-6 animate-settle"><IdSlip school={school} slip={slip} /></div>}
      <div className="mt-5 empty:hidden"><Problem>{problem}</Problem></div>

      {doing === "edit" ? (
        <form onSubmit={save} className="mt-6 animate-settle space-y-5">
          <Field label="Full name">{(own) => <input {...own} name="full_name" defaultValue={person.name} required maxLength={120} />}</Field>
          {student ? (
            <>
              <Field label="Class" hint="Marks and attendance move with the student.">
                {(own) => <select {...own} name="class_id" defaultValue={person.edit.class_id}>{classes.map((one) => <option key={one.id} value={one.id}>{one.name}</option>)}</select>}
              </Field>
              <Field label="Roll number" hint="Empty means the next free number of a new class.">{(own) => <input {...own} name="roll_no" type="number" min={1} max={999} defaultValue={person.edit.roll_no} />}</Field>
              <Field label="Admission number">{(own) => <input {...own} name="admission_no" defaultValue={person.edit.admission_no} maxLength={20} />}</Field>
            </>
          ) : person.fixed ? (
            <>
              <input type="hidden" name="email" value={person.edit.email} />
              <p className="text-sm text-soft">This is a one-click demo account, so only its name can be changed.</p>
            </>
          ) : (
            <>
              <Field label="Email (not needed)">{(own) => <input {...own} name="email" type="email" defaultValue={person.edit.email} maxLength={254} />}</Field>
              {person.kind === "teacher" && (
                <Field label="Level" hint="Heads, class teachers and subjects are chosen on the page Classes.">
                  {(own) => (
                    <select {...own} name="level" defaultValue={person.edit.level ?? ""}>
                      <option value="">Teacher</option>
                      {Object.entries(LEVELS).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
                    </select>
                  )}
                </Field>
              )}
            </>
          )}
          <div className="flex flex-wrap gap-3">
            <button disabled={working} className="button disabled:opacity-60">{working ? "Saving" : "Save"}</button>
            <button type="button" onClick={() => go("look")} className="button-quiet">Cancel</button>
          </div>
        </form>
      ) : doing === "children" ? (
        <div className="mt-6 animate-settle space-y-5">
          <ChildPicker students={students} chosen={children} onChange={choose} />
          <div className="flex flex-wrap gap-3">
            <button type="button" disabled={working} className="button disabled:opacity-60" onClick={() => run(() => setChildren(person.id, children), `The children of ${person.name} are saved.`)}>{working ? "Saving" : "Save the children"}</button>
            <button type="button" onClick={() => go("look")} className="button-quiet">Cancel</button>
          </div>
        </div>
      ) : (
        <>
          <dl className="mt-7 border-t border-rule">
            {person.facts.map(({ name, lines }) => (
              <div key={name} className="grid gap-x-6 gap-y-1 border-b border-rule py-4 sm:grid-cols-[9rem_minmax(0,1fr)]">
                <dt className="text-soft">{name}</dt>
                <dd className="space-y-1 font-medium break-words">{lines.map((line, at) => <p key={at}>{line}</p>)}</dd>
              </div>
            ))}
          </dl>
          {doing === "reset" && (
            <Ask working={working} onKeep={() => go("look")} yes="Make a new password" act={() => run(() => resetPassword(person.id), `${person.name} has a new starting password.`, setSlip)}>
              The present password stops working at once, and {person.name} is logged out everywhere.
            </Ask>
          )}
          {doing === "switch" && (
            <Ask working={working} onKeep={() => go("look")} yes={off ? "Bring back" : "Switch off"} act={() => run(() => switchPerson(student ? "students" : "users", person.id, off), off ? `${person.name} is back.` : `${person.name} is switched off.`)}>
              {off
                ? "The ID works again and counts as used."
                : student
                  ? "Teachers and parents no longer see this student. Marks and attendance are kept, and you can bring the student back."
                  : "This login stops working at once. Everything in the records is kept, and you can bring it back."}
            </Ask>
          )}
          {doing === "look" && (
            <div className="mt-6 space-y-4">
              <div className="flex flex-wrap gap-3">
                <button type="button" className="button" onClick={() => go("edit")}>Edit</button>
                {person.kind === "parent" && !person.fixed && <button type="button" className="button-quiet" onClick={() => { choose(person.edit.children ?? []); go("children"); }}>Choose children</button>}
                {!student && !person.fixed && !off && <button type="button" className="button-quiet" onClick={() => go("reset")}><Key className="size-4" />New starting password</button>}
                {!person.fixed && <button type="button" className="button-quiet" onClick={() => go("switch")}>{off ? "Bring back" : "Switch off"}</button>}
              </div>
              <div className="flex flex-wrap gap-x-5 border-t border-rule pt-3">
                {person.ask && <Link href={`/ask?q=${encodeURIComponent(person.ask)}`} className="link inline-flex min-h-11 items-center">Ask about attendance</Link>}
                {person.places.slice(0, 4).map((name) => (
                  <Link key={name} href={`/classes?class=${name}`} className="link inline-flex min-h-11 items-center">Open class {name}</Link>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </Panel>
  );
}

/** The question before something that takes effect at once. */
function Ask({ children, yes, working, act, onKeep }: { children: React.ReactNode; yes: string; working: boolean; act: () => void; onKeep: () => void }) {
  return (
    <div className="mt-6 animate-settle rounded-md border border-edge bg-accent-wash p-5">
      <p className="leading-7">{children}</p>
      <div className="mt-4 flex flex-wrap gap-3">
        <button type="button" disabled={working} onClick={act} className="button disabled:opacity-60">{working ? "One moment" : yes}</button>
        <button type="button" onClick={onKeep} className="button-quiet bg-sheet">Keep it as it is</button>
      </div>
    </div>
  );
}
