"use client";

import { useState, useTransition } from "react";
import { saveSettings } from "@/app/school-actions";
import { minuteOf } from "@/lib/school";
import type { Period, Settings } from "@/lib/types";
import { Field, Problem, Toast } from "./form";
import { Close, Plus } from "./icons";

const LONGEST = 12;
/** On a phone the browser opens its clock from the field itself, so its small picture makes room. */
const TIME = "field min-w-0 max-sm:px-2 max-sm:[&::-webkit-calendar-picker-indicator]:hidden";
const time = (minute: number) => `${String(Math.floor(minute / 60)).padStart(2, "0")}:${String(minute % 60).padStart(2, "0")}`;

/** School year, days of the week and the periods of a day. They are saved together. */
export function SettingsForm({ settings }: { settings: Settings }) {
  const [year, setYear] = useState(settings.academic_year);
  const [days, setDays] = useState(settings.week_days);
  const [periods, setPeriods] = useState<Period[]>(settings.periods.map((one) => ({ ...one, starts_at: one.starts_at.slice(0, 5), ends_at: one.ends_at.slice(0, 5) })));
  const [problem, setProblem] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [working, start] = useTransition();
  const change = (at: number, part: Partial<Period>) => setPeriods(periods.map((one, index) => (index === at ? { ...one, ...part } : one)));

  function add() {
    const last = periods.at(-1);
    const from = last ? Math.min(minuteOf(last.ends_at), 22 * 60) : 8 * 60;
    setPeriods([...periods, { period: periods.length + 1, starts_at: time(from), ends_at: time(from + 45) }]);
  }

  function save(event: React.FormEvent) {
    event.preventDefault();
    setDone(null);
    if (periods.some((one) => !one.starts_at || !one.ends_at)) return setProblem("Write both times of every period.");
    setProblem(null);
    start(async () => {
      const answer = await saveSettings({ academic_year: year.trim(), week_days: days, periods });
      if (answer.problem !== undefined) return setProblem(answer.problem);
      setDone("The settings are saved.");
    });
  }

  return (
    <form onSubmit={save} className="sheet space-y-7 p-5 sm:p-7">
      <div className="grid gap-5 sm:grid-cols-2">
        <Field label="School year" hint="Like 2026-27. All classes move to it.">{(own) => <input {...own} value={year} maxLength={7} onChange={(event) => setYear(event.target.value)} />}</Field>
        <Field label="School days">
          {(own) => <select {...own} value={days} onChange={(event) => setDays(Number(event.target.value))}><option value={5}>Monday to Friday</option><option value={6}>Monday to Saturday</option></select>}
        </Field>
      </div>
      <section aria-labelledby="bells">
        <h2 id="bells" className="text-2xl">Bell times</h2>
        <p className="mt-1 leading-7 text-soft">Lessons follow when a time changes. Leave a gap for a break.</p>
        <ol className="mt-4 border-t border-rule">
          {periods.map((one, at) => (
            <li key={at} className="grid grid-cols-[1rem_minmax(0,1fr)_minmax(0,1fr)_2.75rem] items-center gap-2 sm:gap-3 border-b border-rule py-2.5">
              <span className="font-mono text-sm text-soft">{at + 1}</span>
              <input type="time" aria-label={`Period ${at + 1} starts`} className={TIME} value={one.starts_at} onChange={(event) => change(at, { starts_at: event.target.value })} />
              <input type="time" aria-label={`Period ${at + 1} ends`} className={TIME} value={one.ends_at} onChange={(event) => change(at, { ends_at: event.target.value })} />
              {at === periods.length - 1 && (
                <button type="button" aria-label={`Take away period ${at + 1}`} onClick={() => setPeriods(periods.slice(0, -1))} className="grid size-11 place-items-center rounded-full hover:bg-accent-wash"><Close className="size-5" /></button>
              )}
            </li>
          ))}
          {periods.length === 0 && <li className="border-b border-rule py-4 text-soft">No periods yet. Add the first one.</li>}
        </ol>
        {periods.length < LONGEST && <button type="button" onClick={add} className="button-quiet mt-4"><Plus className="size-4" />Add a period</button>}
      </section>
      <Problem>{problem}</Problem>
      <button disabled={working} className="button disabled:opacity-60">{working ? "Saving" : "Save the settings"}</button>
      <Toast>{done}</Toast>
    </form>
  );
}
