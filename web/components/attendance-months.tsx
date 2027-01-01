import { shortDate } from "@/lib/dates";
import type { Mark } from "@/lib/types";

const LOOK = {
  present: "border-rule text-soft",
  late: "border-marigold font-medium",
  absent: "border-marigold bg-marigold font-medium text-navy",
};
const LETTER = { present: "P", late: "L", absent: "A" };

function month(day: string): string {
  return new Intl.DateTimeFormat("en-GB", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(day));
}

/** The register itself: one box for each school day, with its letter. The dates follow in words. */
export function AttendanceMonths({ records }: { records: Mark[] }) {
  const months = Map.groupBy(records, (one) => month(one.day));
  return (
    <div className="border-t border-rule">
      {[...months].reverse().map(([name, days]) => {
        const dates = (status: Mark["status"]) =>
          days.filter((one) => one.status === status).map((one) => shortDate(one.day).replace(/ \d{4}$/, ""));
        const absent = dates("absent");
        const late = dates("late");
        return (
          <section key={name} className="grid gap-x-8 gap-y-3 border-b border-rule py-5 md:grid-cols-[11rem_1fr]">
            <div>
              <h3 className="text-lg">{name}</h3>
              <p className="font-mono text-sm text-soft">
                {days.length - absent.length} of {days.length} days
              </p>
            </div>
            <div>
              <div aria-hidden="true" className="flex flex-wrap gap-1">
                {days.map((one) => (
                  <span
                    key={one.day}
                    title={`${shortDate(one.day)}: ${one.status}`}
                    className={`grid size-7 place-items-center border font-mono text-xs ${LOOK[one.status]}`}
                  >
                    {LETTER[one.status]}
                  </span>
                ))}
              </div>
              <p className="mt-2 text-sm leading-6 text-soft">
                {absent.length ? `Absent: ${absent.join(", ")}. ` : "No absence. "}
                {late.length > 0 && `Late: ${late.join(", ")}.`}
              </p>
            </div>
          </section>
        );
      })}
    </div>
  );
}
