"use client";

import { useEffect, useRef, useState, useTransition } from "react";
import { addPerson, type NewPerson } from "@/app/school-actions";
import { LEVELS, LOGINS } from "@/lib/roles";
import type { IdSlip as Slip, PersonKind } from "@/lib/types";
import { ChildPicker, type Pupil } from "./child-picker";
import { Field, Problem } from "./form";
import { Check, Plus } from "./icons";
import { IdSlip } from "./id-slip";
import { Panel } from "./side-panel";

const KINDS: PersonKind[] = ["student", "teacher", "parent", "admin"];
const PLACE: Record<PersonKind, string> = { student: "Class", teacher: "Level", parent: "Children", admin: "Rights" };

/** One new ID in three short steps, then the slip with its starting password. */
export function AddPerson({ school, kind: first, classes, students }: {
  school: string;
  kind: PersonKind;
  classes: { id: number; name: string }[];
  students: Pupil[];
}) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" className="button" onClick={() => setOpen(true)}><Plus className="size-5" />Add a person</button>
      {open && (
        <Panel name="Add a person" onClose={() => setOpen(false)}>
          <Steps school={school} first={first} classes={classes} students={students} />
        </Panel>
      )}
    </>
  );
}

function Steps({ school, first, classes, students }: { school: string; first: PersonKind; classes: { id: number; name: string }[]; students: Pupil[] }) {
  const empty: NewPerson = { kind: first, full_name: "", email: "", level: null, class_id: classes[0]?.id ?? null, roll_no: null, admission_no: "", child_ids: [] };
  const [step, setStep] = useState(0);
  const [person, setPerson] = useState(empty);
  const [problem, setProblem] = useState<string | null>(null);
  const [slip, setSlip] = useState<Slip | null>(null);
  const [working, start] = useTransition();
  const title = useRef<HTMLHeadingElement>(null);
  const moved = useRef(false);
  // A new step is read out, and the keyboard goes on from its title.
  useEffect(() => { if (moved.current) title.current?.focus(); }, [step, slip]);

  const set = (change: Partial<NewPerson>) => setPerson({ ...person, ...change });
  const go = (to: number) => { moved.current = true; setProblem(null); setStep(to); };
  const { kind } = person;
  const names = ["Who", PLACE[kind], "Check"];

  function next(event: React.FormEvent) {
    event.preventDefault();
    if (step === 0 && person.full_name.trim().length < 2) return setProblem("Write the full name.");
    if (step === 1 && kind === "student" && !person.class_id) return setProblem("Add a class first, on the page Classes.");
    if (step < 2) return go(step + 1);
    setProblem(null);
    start(async () => {
      // Only what belongs to this kind of person is sent.
      const done = await addPerson({
        kind,
        full_name: person.full_name,
        ...(kind !== "student" && { email: person.email }),
        ...(kind === "teacher" && { level: person.level }),
        ...(kind === "parent" && { child_ids: person.child_ids }),
        ...(kind === "student" && { class_id: person.class_id, roll_no: person.roll_no, admission_no: person.admission_no }),
      });
      if (done.problem !== undefined) return setProblem(done.problem);
      moved.current = true;
      setSlip(done.data);
    });
  }

  if (slip) {
    return (
      <div className="animate-settle">
        <h2 ref={title} tabIndex={-1} className="flex items-center gap-3 pr-12 text-3xl outline-none"><Check className="tick size-8 text-leaf" />The ID is ready</h2>
        <div className="mt-6"><IdSlip school={school} slip={slip} /></div>
        <button type="button" className="button mt-6" onClick={() => { setSlip(null); setPerson({ ...empty, kind, class_id: person.class_id ?? null }); go(0); }}>Add another person</button>
      </div>
    );
  }
  const facts = [
    ["Name", person.full_name.trim()],
    ["Login", LOGINS[kind]],
    ...(kind !== "student" ? [["Email", person.email?.trim() || "None, the login name is enough"]] : []),
    ...(kind === "teacher" ? [["Level", person.level ? LEVELS[person.level as keyof typeof LEVELS] : "Teacher"]] : []),
    ...(kind === "student" ? [["Class", classes.find((one) => one.id === person.class_id)?.name ?? ""], ["Roll number", person.roll_no ? String(person.roll_no) : "The next free one"], ["Admission number", person.admission_no || "Made from the login name"]] : []),
    ...(kind === "parent" ? [["Children", students.filter((one) => person.child_ids!.includes(one.id)).map((one) => `${one.name} (${one.place})`).join(", ") || "None yet"]] : []),
  ] as [string, string][];
  return (
    <form onSubmit={next} noValidate>
      <ol className="flex gap-2 pr-12" aria-label="Steps">
        {names.map((name, at) => (
          <li key={at} aria-current={at === step ? "step" : undefined} className={`grow border-t-4 pt-1.5 text-sm ${at <= step ? "border-accent font-medium" : "border-rule text-soft"}`}>{at + 1}. {name}</li>
        ))}
      </ol>
      <h2 ref={title} tabIndex={-1} className="mt-6 text-3xl outline-none">{step === 0 ? "Who is it?" : step === 1 ? names[1] : "Is everything right?"}</h2>
      <div key={step} className="mt-5 animate-settle space-y-5">
        {step === 0 && (
          <>
            <fieldset>
              <legend className="mb-1.5 text-sm font-medium">Kind of ID</legend>
              <div className="grid grid-cols-2 gap-2">
                {KINDS.map((one) => (
                  <label key={one} className="flex min-h-12 cursor-pointer items-center gap-2.5 rounded-md border border-edge px-3 transition-colors hover:bg-accent-wash has-checked:border-accent has-checked:bg-accent-wash has-checked:font-medium has-focus-visible:outline-3 has-focus-visible:outline-marigold">
                    <input type="radio" name="kind" checked={kind === one} onChange={() => set({ kind: one })} className="size-4 accent-(--accent)" />
                    {LOGINS[one]}
                  </label>
                ))}
              </div>
            </fieldset>
            <Field label="Full name">{(own) => <input {...own} value={person.full_name} maxLength={120} autoComplete="off" onChange={(event) => set({ full_name: event.target.value })} />}</Field>
            {kind !== "student" && (
              <Field label="Email (not needed)" hint="EduNest makes a login name in any case.">
                {(own) => <input {...own} type="email" value={person.email} maxLength={254} autoComplete="off" onChange={(event) => set({ email: event.target.value })} />}
              </Field>
            )}
          </>
        )}
        {step === 1 && kind === "student" && (
          <>
            <Field label="Class" hint={classes.length ? undefined : "There is no class yet. Add one on the page Classes."}>
              {(own) => <select {...own} value={person.class_id ?? ""} onChange={(event) => set({ class_id: Number(event.target.value) })}>{classes.map((one) => <option key={one.id} value={one.id}>{one.name}</option>)}</select>}
            </Field>
            <Field label="Roll number (not needed)" hint="Empty means the next free number.">{(own) => <input {...own} type="number" min={1} max={999} value={person.roll_no ?? ""} onChange={(event) => set({ roll_no: event.target.value ? Number(event.target.value) : null })} />}</Field>
            <Field label="Admission number (not needed)">{(own) => <input {...own} value={person.admission_no} maxLength={20} onChange={(event) => set({ admission_no: event.target.value })} />}</Field>
          </>
        )}
        {step === 1 && kind === "teacher" && (
          <Field label="Level" hint="A principal and a vice principal read the whole school. Subjects, class teachers and heads are chosen on the page Classes.">
            {(own) => (
              <select {...own} value={person.level ?? ""} onChange={(event) => set({ level: event.target.value || null })}>
                <option value="">Teacher</option>
                {Object.entries(LEVELS).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
              </select>
            )}
          </Field>
        )}
        {step === 1 && kind === "parent" && <ChildPicker students={students} chosen={person.child_ids!} onChange={(child_ids) => set({ child_ids })} />}
        {step === 1 && kind === "admin" && <p className="leading-7">A school admin can add people, change classes and read everything in this school, including risk. Give this ID only to someone who runs the office.</p>}
        {step === 2 && (
          <dl className="border-t border-rule">
            {facts.map(([name, value]) => (
              <div key={name} className="grid grid-cols-[9rem_minmax(0,1fr)] gap-4 border-b border-rule py-3"><dt className="text-soft">{name}</dt><dd className="font-medium break-words">{value}</dd></div>
            ))}
          </dl>
        )}
        <Problem>{problem}</Problem>
        <div className="flex flex-wrap gap-3 pt-2">
          <button disabled={working} className="button disabled:opacity-60">{step < 2 ? "Next" : working ? "Making the ID" : "Make the ID"}</button>
          {step > 0 && <button type="button" className="button-quiet" onClick={() => go(step - 1)}>Back</button>}
        </div>
      </div>
    </form>
  );
}
