import { weekdayToday } from "@/lib/school";
import type { Slot } from "@/lib/types";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const clock = (time: string) => `${Number(time.slice(0, 2)) % 12 || 12}:${time.slice(3, 5)}`;

export function Timetable({ slots, name }: { slots: Slot[]; name: string }) {
  if (slots.length === 0) return <p className="py-8 text-soft">No timetable has been entered for {name}.</p>;
  const today = weekdayToday();
  const days = [...new Set(slots.map((slot) => slot.weekday))].sort();
  const periods = [...new Map(slots.map((slot) => [slot.period, slot])).values()].sort(
    (a, b) => a.period - b.period,
  );
  const at = (day: number, period: number) =>
    slots.find((slot) => slot.weekday === day && slot.period === period);
  return (
    <>
      <table className="hidden w-full table-fixed text-left md:table">
        <caption className="sr-only">Timetable of {name}</caption>
        <thead>
          <tr className="border-b border-ink">
            <th scope="col" className="w-20 border-r-2 border-margin py-3 text-sm font-normal text-soft">Time</th>
            {days.map((day) => (
              <th key={day} scope="col" className={`py-3 pl-3 font-medium ${day === today ? "bg-wash" : ""}`}>
                {DAYS[day - 1]}
                {day === today && <span className="block text-xs font-normal">Today</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {periods.map(({ period, starts_at }) => (
            <tr key={period} className="border-b border-rule align-top">
              <th scope="row" className="border-r-2 border-margin py-3 font-mono text-sm font-normal text-soft">
                {clock(starts_at)}
              </th>
              {days.map((day) => {
                const slot = at(day, period);
                return (
                  <td key={day} className={`py-3 pr-2 pl-3 text-sm ${day === today ? "bg-wash dark:bg-sheet" : ""}`}>
                    <span className="block font-medium">{slot?.subject_name ?? "Free"}</span>
                    <span className="block text-soft">{slot?.teacher_name}</span>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <div className="border-t border-ink md:hidden">
        {days.map((day) => (
          <details key={day} open={day === (days.includes(today) ? today : days[0])} className="border-b border-rule">
            <summary className="min-h-12 py-3 font-medium marker:text-edge">
              {DAYS[day - 1]}
              {day === today && <span className="ml-2 bg-wash px-2 py-0.5 text-xs">Today</span>}
            </summary>
            <ol className="pb-4">
              {slots
                .filter((slot) => slot.weekday === day)
                .map((slot) => (
                  <li key={slot.period} className="grid grid-cols-[4rem_1fr]">
                    <span className="border-r-2 border-margin py-2 font-mono text-sm text-soft">{clock(slot.starts_at)}</span>
                    <span className="py-2 pl-4">
                      {slot.subject_name}
                      <span className="block text-sm text-soft">{slot.teacher_name}</span>
                    </span>
                  </li>
                ))}
            </ol>
          </details>
        ))}
      </div>
    </>
  );
}
