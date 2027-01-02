import { Check, Flag, Halt } from "./icons";

export type Point = { label: string; value: number | null };

const said = (value: number | null) => (value === null ? "no record" : `${value}%`);
const at = (i: number) => ({ "--i": i }) as React.CSSProperties;

/** The same values in words, for people who do not see the chart. */
function Words({ points }: { points: Point[] }) {
  return (
    <ul className="sr-only">
      {points.map(({ label, value }) => (
        <li key={label}>{label}: {said(value)}</li>
      ))}
    </ul>
  );
}

function Tip({ children }: { children: React.ReactNode }) {
  return (
    <span className="pointer-events-none absolute bottom-full left-1/2 z-10 mb-2 -translate-x-1/2 rounded bg-ink px-2 py-1 font-mono text-xs whitespace-nowrap text-paper opacity-0 transition-opacity group-hover/point:opacity-100">
      {children}
    </span>
  );
}

/** A figure that counts up once. The true value is always in the text. */
export function Count({ value, end = "" }: { value: number; end?: string }) {
  const [whole, part] = String(value).split(".");
  return (
    <span className="whitespace-nowrap">
      <span className="relative inline-block">
        <span className="opacity-0">{whole}</span>
        <span aria-hidden="true" className="count absolute inset-0 text-right" style={{ "--n": Number(whole) } as React.CSSProperties} />
      </span>
      {part && `.${part}`}
      {end}
    </span>
  );
}

const inPercent = (i: number, all: number) => (all === 1 ? 50 : (i / (all - 1)) * 100);

/** Percentages over time. The scale starts just under the lowest value and its ends are written. */
export function LineChart({ points }: { points: Point[] }) {
  const values = points.flatMap(({ value }) => (value === null ? [] : [value]));
  const low = Math.max(0, Math.floor((Math.min(100, ...values) - 5) / 10) * 10);
  const up = (value: number) => ((value - low) / (100 - low)) * 100;
  const known = points.flatMap(({ value }, i) => (value === null ? [] : [{ x: inPercent(i, points.length), y: 100 - up(value) }]));
  const line = known.map(({ x, y }, i) => `${i ? "L" : "M"}${x} ${y}`).join("");
  const last = points.findLastIndex(({ value }) => value !== null);
  return (
    <div>
      <Words points={points} />
      <div aria-hidden="true" className="grid grid-cols-[2.25rem_1fr] text-xs text-soft">
        <div className="relative h-36 font-mono">
          {[100, (100 + low) / 2, low].map((tick, i) => (
            <span key={tick} className="absolute -translate-y-1/2" style={{ top: `${i * 50}%` }}>{tick}</span>
          ))}
        </div>
        <div className="relative mr-7 ml-3 h-36">
          {[0, 50, 100].map((top) => (
            <span key={top} className="absolute -inset-x-3 h-px bg-rule" style={{ top: `${top}%` }} />
          ))}
          <div className="absolute inset-0 animate-unroll">
            <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="size-full overflow-visible text-accent">
              {known.length > 1 && (
                <path d={`${line}L${known.at(-1)!.x} 100L${known[0]!.x} 100Z`} fill="currentColor" opacity="0.1" />
              )}
              <path d={line} fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
            </svg>
          </div>
          {points.map(({ label, value }, i) =>
            value === null ? null : (
              <span
                key={label}
                className="group/point absolute grid size-8 -translate-1/2 place-items-center"
                style={{ left: `${inPercent(i, points.length)}%`, top: `${100 - up(value)}%` }}
              >
                <span className={`rounded-full bg-accent ring-2 ring-sheet transition-transform group-hover/point:scale-140 ${i === last ? "size-2.5" : "size-2"}`} />
                <Tip>{label}: {value}%</Tip>
              </span>
            ),
          )}
        </div>
        <div className="relative col-start-2 mt-3 mr-7 ml-3 h-5">
          {points.map(({ label }, i) => (
            <span key={label} className="absolute -translate-x-1/2 whitespace-nowrap" style={{ left: `${inPercent(i, points.length)}%` }}>
              {label}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

/** One column for each exam, from 0 to 100 percent. The latest is strongest. */
export function Columns({ points }: { points: Point[] }) {
  return (
    <div>
      <Words points={points} />
      <div aria-hidden="true" className="flex h-44 max-w-sm border-b border-edge">
        {points.map(({ label, value }, i) => (
          <div key={label} className="flex flex-1 flex-col items-center justify-end">
            <span className="mb-1.5 font-mono text-sm">{value === null ? "–" : `${value}%`}</span>
            <span style={{ height: `${(value ?? 0) * 1.4}px`, ...at(i) }} className={`w-6 origin-bottom animate-grow rounded-t ${i === points.length - 1 ? "bg-accent" : "bg-accent/45"}`} />
          </div>
        ))}
      </div>
      <div aria-hidden="true" className="flex max-w-sm pt-2 text-center text-xs text-soft">
        {points.map(({ label }) => <span key={label} className="flex-1">{label}</span>)}
      </div>
    </div>
  );
}

/** Parts of a whole, drawn one after the other. The caller writes the legend beside it. */
export function Ring({ parts, children }: { parts: { value: number; look: string }[]; children: React.ReactNode }) {
  const whole = parts.reduce((sum, { value }) => sum + value, 0) || 1;
  const gap = parts.filter(({ value }) => value > 0).length > 1 ? 1.2 : 0;
  const lengths = parts.map(({ value }) => (value / whole) * 100);
  return (
    <div className="relative grid size-36 shrink-0 place-items-center">
      <svg viewBox="0 0 42 42" aria-hidden="true" className="absolute inset-0 -rotate-90">
        <circle cx="21" cy="21" r="15.9155" fill="none" strokeWidth="4.5" className="stroke-rule" />
        {parts.map(({ value, look }, i) =>
          value === 0 ? null : (
            <circle
              key={look}
              cx="21"
              cy="21"
              r="15.9155"
              fill="none"
              strokeWidth="4.5"
              strokeDasharray={`${Math.max(lengths[i]! - gap, 0.8)} 100`}
              strokeDashoffset={-lengths.slice(0, i).reduce((sum, length) => sum + length, 0)}
              style={{ animationDelay: `${i * 120}ms` }}
              className={`animate-sweep ${look}`}
            />
          ),
        )}
      </svg>
      <div className="relative text-center">{children}</div>
    </div>
  );
}

/** A bar from 0 to 100 percent. Its value must also be written next to it. */
export function Progress({ percent, look = "bg-accent", order = 0 }: { percent: number; look?: string; order?: number }) {
  return (
    <span aria-hidden="true" className="block h-2 overflow-hidden rounded-full bg-rule">
      <span style={{ width: `${percent}%`, ...at(order) }} className={`block h-full origin-left animate-widen rounded-full ${look}`} />
    </span>
  );
}

/**
 * A small line without a scale, for a tile. The values are written elsewhere on the same page. It always
 * covers at least 30 points, so that a small change does not look like a fall.
 */
export function Spark({ points }: { points: Point[] }) {
  const known = points.flatMap(({ value }) => (value === null ? [] : [value]));
  if (known.length < 2) return null;
  const middle = (Math.min(...known) + Math.max(...known)) / 2;
  const span = Math.max(30, Math.max(...known) - Math.min(...known));
  const low = Math.min(middle - span / 2, 100 - span);
  const y = (value: number) => 100 - ((value - low) / span) * 100;
  return (
    <span aria-hidden="true" className="relative block h-9 w-20 animate-unroll">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="size-full overflow-visible text-accent">
        <polyline
          points={known.map((value, i) => `${inPercent(i, known.length)},${y(value)}`).join(" ")}
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinejoin="round"
          strokeLinecap="round"
          vectorEffect="non-scaling-stroke"
        />
      </svg>
      <span className="absolute left-full size-2 -translate-1/2 rounded-full bg-accent ring-2 ring-sheet" style={{ top: `${y(known.at(-1)!)}%` }} />
    </span>
  );
}

const STATES = {
  risk: { Mark: Flag, look: "border-brick bg-brick-wash [&>svg]:text-brick" },
  attention: { Mark: Halt, look: "border-marigold bg-wash [&>svg]:text-notice" },
  good: { Mark: Check, look: "border-leaf bg-leaf-wash [&>svg]:text-leaf" },
};

/** A status in words, with a mark and a colour that say the same. */
export function Status({ kind, children }: { kind: keyof typeof STATES; children: React.ReactNode }) {
  const { Mark, look } = STATES[kind];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-sm font-medium whitespace-nowrap text-ink ${look}`}>
      <Mark className="size-3.5" />
      {children}
    </span>
  );
}
