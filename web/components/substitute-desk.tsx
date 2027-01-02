"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { addSubstitute, removeSubstitute } from "@/app/school-actions";
import { longDate } from "@/lib/dates";
import { clock } from "@/lib/school";
import type { Done, Lesson, Period, Substitution } from "@/lib/types";
import { Empty } from "./empty";
import { Choice, Field, Problem, Toast } from "./form";

type Named = { id: number; name: string };

/** One day, one absent teacher, and somebody else for each of their lessons. */
export function SubstituteDesk({ day, first, lessons, substitutions, classes, subjects, teachers, periods }: {
  day: string;
  first: string;
  lessons: Lesson[];
  substitutions: Substitution[];
  classes: Named[];
  subjects: Named[];
  teachers: (Named & { active: boolean })[];
  periods: Period[];
}) {
  const router = useRouter();
  const [absent, setAbsent] = useState(String(substitutions[0]?.absent_id ?? ""));
  const [problem, setProblem] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [working, start] = useTransition();
  const name = (list: Named[], id: number) => list.find((one) => one.id === id)?.name ?? "";
  const teaching = teachers.filter((one) => lessons.some((each) => each.teacher_id === one.id));
  const own = lessons.filter((one) => one.teacher_id === Number(absent)).sort((a, b) => a.period - b.period);
  const substituteFor = (one: Lesson) => substitutions.find((each) => each.class_id === one.class_id && each.period === one.period);
  const free = (one: Lesson) =>
    teachers.filter(
      (each) =>
        each.active &&
        each.id !== one.teacher_id &&
        !lessons.some((other) => other.teacher_id === each.id && other.period === one.period) &&
        !substitutions.some((other) => other.absent_id === each.id || (other.substitute_id === each.id && other.period === one.period)),
    );

  function run(action: () => Promise<Done<unknown>>, words: string) {
    setProblem(null);
    setDone(null);
    start(async () => {
      const answer = await action();
      if (answer.problem !== undefined) return setProblem(answer.problem);
      setDone(words);
    });
  }

  return (
    <>
      <div className="mb-6 flex flex-wrap items-end gap-4">
        <Field label="Day" className="w-48">
          {(own) => <input {...own} type="date" defaultValue={day} min={first} onChange={(event) => event.target.value >= first && router.replace(`/timetable?view=substitutes&day=${event.target.value}`, { scroll: false })} />}
        </Field>
        <Choice label="Who is away" value={absent} onChange={(value) => { setAbsent(value); setProblem(null); }} options={[{ value: "", name: "Choose a teacher" }, ...teaching.map((one) => ({ value: String(one.id), name: one.name }))]} />
      </div>
      <div className="mb-4 empty:hidden"><Problem>{problem}</Problem></div>
      {lessons.length === 0 ? (
        <Empty art="register" title="No lessons on this day">{longDate(day)} is free for everyone. Choose another day.</Empty>
      ) : own.length === 0 ? (
        <Empty art="register" title="Nobody is away yet">Choose the teacher who is away on {longDate(day)}.</Empty>
      ) : (
        <section aria-labelledby="away" className="sheet animate-settle px-4 py-5 sm:px-6">
          <h2 id="away" className="text-2xl">Lessons of {name(teachers, Number(absent))}, {longDate(day)}</h2>
          <ul className="mt-3 border-t border-rule">
            {own.map((one) => {
              const now = substituteFor(one);
              const what = `${name(subjects, one.subject_id)} in ${name(classes, one.class_id)}`;
              return (
                <li key={one.period} className="grid items-center gap-x-6 gap-y-2 border-b border-rule py-3 sm:grid-cols-[4rem_minmax(0,1fr)_minmax(0,1.2fr)]">
                  <span className="font-mono text-sm text-soft">{clock(periods.find((each) => each.period === one.period)?.starts_at ?? "00:00")}</span>
                  <span className="font-medium">{what}</span>
                  {now ? (
                    <span className="flex flex-wrap items-center justify-between gap-3">
                      <span>{name(teachers, now.substitute_id)} takes it</span>
                      <button type="button" disabled={working} className="button-quiet" onClick={() => run(() => removeSubstitute(now.id), `${what} has no substitute now.`)}>Take back<span className="sr-only"> the substitute for {what}</span></button>
                    </span>
                  ) : (
                    <select
                      aria-label={`Substitute for ${what}`}
                      value=""
                      disabled={working}
                      className="field"
                      onChange={(event) => {
                        const substitute = Number(event.target.value);
                        run(() => addSubstitute({ day, class_id: one.class_id, period: one.period, substitute_id: substitute }), `${name(teachers, substitute)} takes ${what}.`);
                      }}
                    >
                      <option value="">{free(one).length ? "Choose a free teacher" : "Nobody is free at this time"}</option>
                      {free(one).map((each) => <option key={each.id} value={each.id}>{each.name}</option>)}
                    </select>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      )}
      <Toast>{done}</Toast>
    </>
  );
}
