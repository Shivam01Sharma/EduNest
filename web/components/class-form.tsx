"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { saveClass } from "@/app/school-actions";
import type { ClassRow } from "@/lib/types";
import { Field, Problem, Toast } from "./form";
import { Plus } from "./icons";
import { Panel } from "./side-panel";

/** Adds a class, or changes the name and the class teacher of `place`. */
export function ClassForm({ teachers, place }: { teachers: { id: number; name: string }[]; place?: ClassRow }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [working, start] = useTransition();

  function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body = { grade: Number(form.get("grade")), section: String(form.get("section")).trim().toUpperCase(), class_teacher_id: Number(form.get("teacher")) || null };
    if (!/^[A-Z0-9]{1,5}$/.test(body.section)) return setProblem("Write a section with 1 to 5 letters or digits, like A.");
    setProblem(null);
    start(async () => {
      const answer = await saveClass(place?.id ?? null, body);
      if (answer.problem !== undefined) return setProblem(answer.problem);
      const name = `${body.grade}-${body.section}`;
      setOpen(false);
      setDone(place ? `${name} is saved.` : `${name} stands on the shelf.`);
      // The address holds the name of the class, so it follows a new name.
      if (place && name !== `${place.grade}-${place.section}`) router.replace(`/classes?class=${name}`);
    });
  }

  const title = place ? `Change ${place.grade}-${place.section}` : "Add a class";
  return (
    <>
      <button type="button" className={place ? "button-quiet" : "button"} onClick={() => { setProblem(null); setOpen(true); }}>
        {!place && <Plus className="size-5" />}
        {place ? "Change name or class teacher" : title}
      </button>
      {open && (
        <Panel name={title} onClose={() => setOpen(false)}>
          <h2 className="pr-12 text-3xl">{title}</h2>
          <form onSubmit={save} className="mt-6 space-y-5">
            <div className="grid grid-cols-2 gap-4">
              <Field label="Grade">
                {(own) => <select {...own} name="grade" defaultValue={place?.grade ?? 9}>{Array.from({ length: 12 }, (_, at) => <option key={at} value={at + 1}>{at + 1}</option>)}</select>}
              </Field>
              <Field label="Section">{(own) => <input {...own} name="section" defaultValue={place?.section} maxLength={5} required placeholder="A" autoComplete="off" />}</Field>
            </div>
            <Field label="Class teacher" hint="Reads attendance, all marks and risk of this class.">
              {(own) => (
                <select {...own} name="teacher" defaultValue={place?.class_teacher_id ?? ""}>
                  <option value="">Choose later</option>
                  {teachers.map((one) => <option key={one.id} value={one.id}>{one.name}</option>)}
                </select>
              )}
            </Field>
            <Problem>{problem}</Problem>
            <button disabled={working} className="button disabled:opacity-60">{working ? "Saving" : place ? "Save" : "Add the class"}</button>
          </form>
        </Panel>
      )}
      <Toast>{done}</Toast>
    </>
  );
}
