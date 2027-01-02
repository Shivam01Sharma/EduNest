"use client";

import { useState, useTransition } from "react";
import { placeLesson, removeLesson, setTeacher } from "@/app/school-actions";
import { clock, counted, DAYS } from "@/lib/school";
import type { Assignment, Lesson, Settings, Subject } from "@/lib/types";
import { Problem, Toast } from "./form";
import { Panel } from "./side-panel";

type Named = { id: number; name: string };
type Teacher = Named & { active: boolean };
type Cell = { day: number; period: number };

/**
 * The week of one class. A subject is chosen on the left, which marks the periods where its teacher
 * is free, and a press on a period places the lesson. Dragging does the same. The school itself
 * decides in the end: a clash comes back as a sentence, and the period shakes once.
 */
export function TimetableDesk({ place, classes, subjects, teachers, own, lessons, settings }: {
  place: Named;
  classes: Named[];
  subjects: Subject[];
  teachers: Teacher[];
  own: Assignment[];
  lessons: Lesson[];
  settings: Settings;
}) {
  const [held, hold] = useState<number | null>(null);
  const [day, setDay] = useState(1); // the day that a phone shows
  const [open, setOpen] = useState<Cell | null>(null);
  const [clash, setClash] = useState<(Cell & { words: string; time: number }) | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [over, setOver] = useState<string | null>(null);
  const [working, start] = useTransition();

  const days = DAYS.slice(0, settings.week_days);
  const teacherOf = (subject: number) => own.find((one) => one.subject_id === subject)?.teacher_id;
  const name = (list: Named[], id: number | undefined) => list.find((one) => one.id === id)?.name ?? "";
  const cloth = (subject: number) => subjects.findIndex((one) => one.id === subject) % 8;
  const load = (teacher: number | undefined) => lessons.filter((one) => one.teacher_id === teacher).length;
  const lessonAt = (cell: Cell) => lessons.find((one) => one.class_id === place.id && one.weekday === cell.day && one.period === cell.period);
  const elsewhere = (teacher: number | undefined, cell: Cell) =>
    lessons.find((one) => one.teacher_id === teacher && one.class_id !== place.id && one.weekday === cell.day && one.period === cell.period);
  const heldTeacher = held === null ? undefined : teacherOf(held);

  function put(subject: number, cell: Cell) {
    const teacher = teacherOf(subject);
    setOver(null);
    setDone(null);
    setClash(null);
    if (!teacher) return setProblem(`Choose who teaches ${name(subjects, subject)} in ${place.name} first.`);
    setProblem(null);
    start(async () => {
      const answer = await placeLesson(place.id, cell.day, cell.period, subject, teacher);
      if (answer.problem !== undefined) return setClash({ ...cell, words: answer.problem, time: Date.now() });
      setOpen(null);
      setDone(`${name(subjects, subject)} is on ${days[cell.day - 1]}, period ${cell.period}.`);
    });
  }

  function clear(cell: Cell) {
    setDone(null);
    start(async () => {
      const answer = await removeLesson(place.id, cell.day, cell.period);
      if (answer.problem !== undefined) return setProblem(answer.problem);
      setOpen(null);
      setDone(`${days[cell.day - 1]}, period ${cell.period} is free now.`);
    });
  }

  function give(subject: Subject, teacher: number) {
    setProblem(null);
    start(async () => {
      const answer = await setTeacher(place.id, subject.id, teacher);
      if (answer.problem !== undefined) return setProblem(answer.problem);
      hold(subject.id);
      setDone(`${name(teachers, teacher)} teaches ${subject.name} in ${place.name} now.`);
    });
  }

  const lesson = open && lessonAt(open);
  const freeTeachers = open ? teachers.filter((one) => one.active && !lessons.some((each) => each.teacher_id === one.id && each.weekday === open.day && each.period === open.period)) : [];
  return (
    <div className="grid items-start gap-6 xl:grid-cols-[17rem_minmax(0,1fr)]">
      <fieldset className="sheet min-w-0 p-4">
        <legend className="sr-only">Subject to place in {place.name}</legend>
        <p aria-hidden="true" className="mb-3 font-serif text-xl font-medium">1. Choose a subject</p>
        <ul className="grid grid-cols-2 gap-2 md:grid-cols-3 xl:grid-cols-1">
          {subjects.map((subject) => {
            const teacher = teacherOf(subject.id);
            const count = lessons.filter((one) => one.class_id === place.id && one.subject_id === subject.id).length;
            return (
              <li key={subject.id} data-cloth={cloth(subject.id)}>
                {teacher ? (
                  <label
                    draggable
                    onDragStart={(event) => { event.dataTransfer.setData("text/plain", String(subject.id)); event.dataTransfer.effectAllowed = "copy"; hold(subject.id); }}
                    className="flex h-full cursor-grab gap-2 rounded-md border border-l-8 border-edge border-l-(--cloth) py-2 pr-2 pl-2 sm:gap-3 sm:pl-3 transition-colors hover:bg-accent-wash has-checked:border-accent has-checked:border-l-(--cloth) has-checked:bg-accent-wash has-focus-visible:outline-3 has-focus-visible:outline-marigold"
                  >
                    <input
                      type="radio"
                      name="subject"
                      checked={held === subject.id}
                      onChange={() => { hold(subject.id); setClash(null); }}
                      onClick={() => held === subject.id && hold(null)}
                      className="mt-1 size-4 shrink-0 accent-(--accent)"
                    />
                    <span className="min-w-0">
                      <span className="block leading-5 font-medium">{subject.name}</span>
                      <span className="block text-sm leading-5">{name(teachers, teacher)}</span>
                      <span className="text-sm leading-5 text-soft max-sm:sr-only sm:block">{count} here, {load(teacher)} of their week</span>
                    </span>
                  </label>
                ) : (
                  <label className="block rounded-md border border-l-8 border-dashed border-edge [border-left-style:solid] border-l-(--cloth) px-3 py-2">
                    <span className="block font-medium">{subject.name}</span>
                    <select aria-label={`Teacher of ${subject.name}`} value="" disabled={working} onChange={(event) => give(subject, Number(event.target.value))} className="field mt-1.5">
                      <option value="">Choose a teacher</option>
                      {teachers.filter((one) => one.active).map((one) => <option key={one.id} value={one.id}>{one.name}, {counted(load(one.id), "lesson")}</option>)}
                    </select>
                  </label>
                )}
              </li>
            );
          })}
        </ul>
      </fieldset>

      <section aria-labelledby="grid" className="min-w-0">
        <div className="mb-3 flex flex-wrap items-baseline justify-between gap-x-6">
          <h2 id="grid" className="font-serif text-xl font-medium">2. Press a period of {place.name}</h2>
          <p role="status" className="text-sm text-soft">
            {working ? "Saving" : held === null ? "Press a period to see who is free" : `Periods where ${name(teachers, heldTeacher)} is free are marked`}
          </p>
        </div>
        <div className="sticky top-2 z-20 mb-3 empty:hidden"><Problem>{clash?.words ?? problem}</Problem></div>
        <div role="group" aria-label="Day" className="mb-3 grid grid-cols-6 gap-1 md:hidden">
          {days.map((one, at) => (
            <button key={one} type="button" aria-pressed={day === at + 1} onClick={() => setDay(at + 1)} className="min-h-11 rounded-md border border-edge bg-sheet text-sm aria-pressed:border-accent aria-pressed:bg-accent aria-pressed:text-sheet">
              {one.slice(0, 3)}
            </button>
          ))}
        </div>
        <table className="sheet w-full table-fixed text-left">
          <caption className="sr-only">Week of {place.name}</caption>
          <thead>
            <tr className="border-b border-ink">
              <th scope="col" className="w-16 border-r-2 border-margin py-3 pl-2 text-sm font-normal text-soft">Time</th>
              {days.map((one, at) => <th key={one} scope="col" className={`px-2 py-3 font-medium ${day === at + 1 ? "" : "max-md:hidden"}`}>{one}</th>)}
            </tr>
          </thead>
          <tbody>
            {settings.periods.map(({ period, starts_at }) => (
              <tr key={period} className="border-b border-rule last:border-0">
                <th scope="row" className="border-r-2 border-margin py-2 pl-2 align-top font-mono text-sm font-normal text-soft">
                  {clock(starts_at)}
                  <span className="block text-xs">P{period}</span>
                </th>
                {days.map((dayName, at) => {
                  const cell = { day: at + 1, period };
                  const now = lessonAt(cell);
                  const busy = elsewhere(heldTeacher, cell);
                  const free = held !== null && !now && !busy;
                  const shaking = clash?.day === cell.day && clash.period === period;
                  const key = `${cell.day}-${period}`;
                  const words = now ? name(subjects, now.subject_id) : held === null ? "Empty" : busy ? `in ${name(classes, busy.class_id)}` : "free";
                  return (
                    <td key={key} className={`h-px p-1 align-top ${day === cell.day ? "" : "max-md:hidden"}`}>
                      <button
                        key={shaking ? clash.time : "calm"}
                        type="button"
                        data-cloth={now ? cloth(now.subject_id) : undefined}
                        aria-disabled={working || undefined}
                        onClick={() => { if (working) return; if (now || held === null) { setClash(null); setProblem(null); setOpen(cell); } else put(held, cell); }}
                        onDragOver={(event) => { event.preventDefault(); if (over !== key) setOver(key); }}
                        onDragLeave={() => setOver(null)}
                        onDrop={(event) => { event.preventDefault(); const subject = Number(event.dataTransfer.getData("text/plain")); if (subjects.some((one) => one.id === subject)) put(subject, cell); }}
                        className={`flex h-full min-h-16 w-full flex-col justify-center rounded-md border px-2 py-1.5 text-left text-sm leading-5 transition-colors ${shaking ? "shakes border-brick bg-brick-wash" : now ? "border-l-8 border-rule border-l-(--cloth) bg-paper hover:border-accent hover:border-l-(--cloth)" : free ? "border-leaf bg-leaf-wash font-medium text-leaf hover:bg-sheet" : "border-dashed border-edge text-soft hover:bg-accent-wash"} ${over === key ? "ring-3 ring-marigold" : ""}`}
                      >
                        <span className="sr-only">{dayName}, period {period}: </span>
                        <span className={now ? "font-medium break-words text-ink" : ""}>{words}</span>
                        {now && <span className="text-xs leading-4 break-words text-soft">{name(teachers, now.teacher_id)}</span>}
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {open && (
        <Panel name={`${days[open.day - 1]}, period ${open.period}`} onClose={() => setOpen(null)}>
          <p className="font-mono text-sm text-soft">{place.name}, {days[open.day - 1]}, period {open.period}, {clock(settings.periods[open.period - 1]!.starts_at)}</p>
          {lesson ? (
            <>
              <h2 className="mt-1 pr-12 text-3xl">{name(subjects, lesson.subject_id)}</h2>
              <p className="mt-2 text-lg">{name(teachers, lesson.teacher_id)}</p>
              <p className="mt-5 leading-7 text-soft">Taking the lesson away makes the period empty. Substitutes for this lesson go too.</p>
              <button type="button" disabled={working} onClick={() => clear(open)} className="button mt-4 disabled:opacity-60">{working ? "One moment" : "Take the lesson away"}</button>
            </>
          ) : (
            <>
              <h2 className="mt-1 pr-12 text-3xl">Nothing here yet</h2>
              <ul aria-label="Subjects that fit" className="mt-5 space-y-2">
                {subjects.filter((one) => freeTeachers.some((each) => each.id === teacherOf(one.id))).map((one) => (
                  <li key={one.id} data-cloth={cloth(one.id)}>
                    <button type="button" disabled={working} onClick={() => put(one.id, open)} className="flex min-h-12 w-full flex-wrap items-center justify-between gap-x-4 rounded-md border border-l-8 border-edge border-l-(--cloth) px-3 py-1.5 text-left hover:bg-accent-wash">
                      <span className="font-medium">{one.name}</span><span className="text-sm text-soft">{name(teachers, teacherOf(one.id))} is free</span>
                    </button>
                  </li>
                ))}
              </ul>
            </>
          )}
          <h3 className="mt-8 text-xl">Free teachers at this time</h3>
          <ul aria-label="Free teachers" className="mt-2 border-t border-rule">
            {freeTeachers.map((one) => (
              <li key={one.id} className="flex justify-between gap-4 border-b border-rule py-2.5"><span>{one.name}</span><span className="text-sm text-soft">{counted(load(one.id), "lesson")} a week</span></li>
            ))}
            {freeTeachers.length === 0 && <li className="py-2.5 text-soft">Everyone teaches now</li>}
          </ul>
        </Panel>
      )}
      <Toast>{done}</Toast>
    </div>
  );
}
