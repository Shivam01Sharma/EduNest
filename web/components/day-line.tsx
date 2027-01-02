"use client";

import { useSyncExternalStore } from "react";
import { clock, DAYS, minuteOf, minuteToday, weekdayToday } from "@/lib/school";
import type { Slot } from "@/lib/types";

/** Changes once a minute, and when the reader comes back to this page. */
function everyMinute(changed: () => void) {
  const timer = setInterval(changed, 15_000);
  document.addEventListener("visibilitychange", changed);
  return () => {
    clearInterval(timer);
    document.removeEventListener("visibilitychange", changed);
  };
}
const nowInWeek = () => weekdayToday() * 10_000 + minuteToday();

/** Today's periods in a line, or the next school day's. The mark glides to the period that is running. */
export function DayLine({ slots, today }: { slots: Slot[]; today: number }) {
  // The server does not know the reader's minute, so the mark is placed after the page has opened.
  const moment = useSyncExternalStore(everyMinute, nowInWeek, () => null);
  const weekday = moment === null ? today : Math.floor(moment / 10_000);
  const minute = moment === null ? null : moment % 10_000;
  const days = [...new Set(slots.map((slot) => slot.weekday))].sort();
  const day = days.find((one) => one >= weekday) ?? days[0];
  const periods = slots.filter((slot) => slot.weekday === day).sort((a, b) => a.period - b.period);
  const first = periods[0];
  if (!first || !day) return null;
  const from = minuteOf(first.starts_at);
  const whole = minuteOf(periods.at(-1)!.ends_at) - from;
  const place = (start: string, end: string) =>
    ({
      "--at": `${((minuteOf(start) - from) / whole) * 100}%`,
      "--size": `${((minuteOf(end) - minuteOf(start)) / whole) * 100}%`,
    }) as React.CSSProperties;
  const spot = "absolute max-md:inset-x-0 max-md:top-(--at) max-md:h-(--size) md:inset-y-0 md:left-(--at) md:w-(--size)";

  const isToday = day === weekday;
  const live = isToday && minute !== null;
  const current = live ? periods.find((one) => minuteOf(one.starts_at) <= minute && minute < minuteOf(one.ends_at)) : undefined;
  const next = live ? periods.find((one) => minuteOf(one.starts_at) > minute) : undefined;
  const marked = current ?? first;
  const line = current
    ? `Now: ${current.subject_name}, until ${clock(current.ends_at)}`
    : next
      ? `Next: ${next.subject_name} at ${clock(next.starts_at)}`
      : live
        ? "The last period is over"
        : `${periods.length} periods, from ${clock(first.starts_at)}`;
  return (
    <section aria-labelledby="day" className="sheet p-5 sm:p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <h2 id="day" className="text-2xl">{isToday ? "Today" : "Next school day"}, {DAYS[day - 1]}</h2>
        <p className="font-medium">{line}</p>
      </div>
      <div className="relative mt-5 h-96 md:h-24">
        <span
          aria-hidden="true"
          style={place(marked.starts_at, marked.ends_at)}
          className={`${spot} p-0.5 transition-all duration-400 ease-page ${current ? "" : "opacity-0"}`}
        >
          <span className="block size-full rounded-md bg-accent" />
        </span>
        <ol>
          {periods.slice(1).map((one, at) => {
            const before = periods[at]!;
            if (minuteOf(one.starts_at) === minuteOf(before.ends_at)) return null;
            return (
              <li key={`break ${one.period}`} style={place(before.ends_at, one.starts_at)} className={`${spot} p-0.5`}>
                <span className="flex size-full items-center gap-4 overflow-hidden px-3 text-sm text-soft max-md:border-y max-md:border-dashed max-md:border-edge md:flex-col md:justify-center md:gap-1 md:border-x md:border-dashed md:border-edge md:px-0.5">
                  <span className="font-mono text-xs max-md:w-10">{clock(before.ends_at)}</span>
                  Break
                </span>
              </li>
            );
          })}
          {periods.map((one) => {
            const now = one === current;
            const over = live && !now && minuteOf(one.ends_at) <= minute;
            return (
              <li key={one.period} style={place(one.starts_at, one.ends_at)} aria-current={now ? "time" : undefined} className={`${spot} p-0.5`}>
                <span
                  className={`flex size-full overflow-hidden rounded-md border px-3 py-2 text-sm leading-5 md:max-xl:px-1.5 md:max-xl:text-[0.8125rem] transition-colors duration-400 max-md:items-center max-md:gap-4 md:flex-col ${now ? "border-transparent text-sheet" : over ? "border-dashed border-edge text-soft" : "border-rule"}`}
                >
                  <span className="font-mono text-xs max-md:w-10">{clock(one.starts_at)}</span>
                  <span className="font-medium md:mt-1">{one.subject_name}</span>
                  {over && <span className="sr-only">, over</span>}
                </span>
              </li>
            );
          })}
        </ol>
      </div>
      <p className="mt-3 text-sm text-soft">From the weekly timetable. Holidays are announced in the notices.</p>
    </section>
  );
}
