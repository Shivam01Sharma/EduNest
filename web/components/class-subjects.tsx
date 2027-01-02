"use client";

import { useState, useTransition } from "react";
import { setTeacher } from "@/app/school-actions";
import { counted } from "@/lib/school";
import type { ClassTeachers, Slot, Subject } from "@/lib/types";
import { Problem, Toast } from "./form";

/** Who teaches which subject in one class. For the admin each teacher can be changed on the spot. */
export function ClassSubjects({ place, name, admin, subjects, own, teachers, slots }: {
  place: number;
  name: string;
  admin: boolean;
  subjects: Subject[];
  own: ClassTeachers["subjects"];
  teachers: { id: number; name: string }[];
  slots: Slot[];
}) {
  const [problem, setProblem] = useState<{ subject: number; words: string } | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [saving, setSaving] = useState<number | null>(null);
  const [, start] = useTransition();
  const shown = admin ? subjects : subjects.filter((one) => own.some((each) => each.subject_id === one.id));
  if (shown.length === 0) return <p className="mt-3 text-soft">{admin ? "No subjects yet. Add them under “Subjects and departments”." : "No subjects yet."}</p>;

  function choose(subject: Subject, teacher: number | null) {
    setProblem(null);
    setDone(null);
    setSaving(subject.id);
    start(async () => {
      const answer = await setTeacher(place, subject.id, teacher);
      setSaving(null);
      if (answer.problem !== undefined) return setProblem({ subject: subject.id, words: answer.problem });
      const chosen = teachers.find((one) => one.id === teacher)?.name;
      setDone(chosen ? `${chosen} teaches ${subject.name} in ${name} now.` : `${subject.name} in ${name} has no teacher now.`);
    });
  }

  return (
    <>
      {admin && <p className="mt-2 max-w-2xl leading-7 text-soft">A change counts at once: the new teacher sees the class, and the old one does not. Marks stay with the students.</p>}
      <ul className="mt-4 border-t border-rule">
        {shown.map((subject) => {
          const now = own.find((one) => one.subject_id === subject.id);
          const lessons = slots.filter((slot) => slot.subject_name === subject.name).length;
          return (
            <li key={subject.id} className="border-b border-rule py-3">
              <div className="grid items-center gap-x-6 gap-y-2 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
                <p className="font-medium">
                  {subject.name}
                  <span className="block text-sm font-normal text-soft">{lessons ? `${counted(lessons, "lesson")} a week` : "Not in the timetable yet"}</span>
                </p>
                {admin ? (
                  <select
                    key={now?.teacher_id ?? "none"}
                    aria-label={`Teacher of ${subject.name}`}
                    className="field"
                    defaultValue={now?.teacher_id ?? ""}
                    disabled={saving === subject.id}
                    onChange={(event) => {
                      const wish = Number(event.target.value) || null;
                      event.target.value = String(now?.teacher_id ?? ""); // until the school has agreed
                      choose(subject, wish);
                    }}
                  >
                    <option value="">Nobody yet</option>
                    {now && !teachers.some((one) => one.id === now.teacher_id) && <option value={now.teacher_id}>{now.teacher_name} (switched off)</option>}
                    {teachers.map((one) => <option key={one.id} value={one.id}>{one.name}</option>)}
                  </select>
                ) : (
                  <p className="sm:text-right">{now?.teacher_name}</p>
                )}
              </div>
              {problem?.subject === subject.id && <div className="mt-3"><Problem>{problem.words}</Problem></div>}
            </li>
          );
        })}
      </ul>
      <Toast>{done}</Toast>
    </>
  );
}
