import type { Trend } from "@/lib/types";
import { Falling, Rising, Steady } from "./icons";

const WORDS = {
  falling: { Mark: Falling, look: "text-brick", word: "Down" },
  rising: { Mark: Rising, look: "text-leaf", word: "Up" },
  steady: { Mark: Steady, look: "text-soft", word: "Steady" },
};

/** One bar for each week or exam, from 0 to 100 percent. The words say the same as the bars. */
export function TrendBars({ name, trend, compared, unit = "" }: { name: string; trend: Trend; compared: string; unit?: string }) {
  const { points, direction, change } = trend;
  const last = points.at(-1);
  const found = direction && WORDS[direction];
  if (!last) {
    return (
      <div>
        <p className="text-xs text-soft">{name}</p>
        <p className="mt-2 text-sm">No records yet</p>
      </div>
    );
  }
  return (
    <div>
      <p className="text-xs text-soft">{name}</p>
      <div className="mt-2 flex items-end gap-4">
        <ul className="flex h-10 items-end gap-0.5">
          {points.map(({ label, percent }, at) => (
            <li
              key={label}
              title={`${label}: ${percent === null ? "no record" : `${percent}%`}`}
              className="flex h-full w-4 items-end rounded-t-[3px] bg-rule"
            >
              <span
                aria-hidden="true"
                style={{ height: `${percent ?? 0}%` }}
                className={`w-full rounded-t-[3px] ${at === points.length - 1 ? "bg-ink" : "bg-edge"}`}
              />
              <span className="sr-only">
                {label}: {percent === null ? "no record" : `${percent}%`}
              </span>
            </li>
          ))}
        </ul>
        <p className="font-mono text-lg leading-none">
          {last.percent === null ? "–" : `${Math.round(last.percent)}%`}
          <span className="mt-1.5 block font-sans text-xs whitespace-nowrap text-soft">{unit}{last.label}</span>
        </p>
      </div>
      {found && (
        <p className={`mt-2 flex items-center gap-1.5 text-sm ${found.look}`} title={compared}>
          <found.Mark />
          {found.word}
          {direction !== "steady" && change !== null && ` ${Math.round(Math.abs(change))} points`}
        </p>
      )}
    </div>
  );
}
