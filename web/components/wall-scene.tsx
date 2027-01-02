import type { School, WallResult } from "@/lib/types";

export type Try = "flying" | WallResult | undefined;

const ROWS = 13;
const BRICKS = Array.from({ length: ROWS }, (_, row) =>
  (row % 2 ? [[440, 20], [462, 38], [502, 38], [542, 18]] : [[440, 38], [480, 38], [520, 40]]).map(([x, width]) => ({ x: x!, width: width!, y: 242 - row * 16 })),
).flat();

function House({ x, roof }: { x: number; roof: string }) {
  return (
    <g transform={`translate(${x} 0)`}>
      <path d="M-110 150h220v110h-220z" fill="var(--d-wall)" />
      <path d="M-122 152-100 122h200l22 30z" fill={roof} />
      <path d="M-34 126h68v134h-68z" fill="var(--d-wall)" />
      <path d="M-46 128 0 92l46 36z" fill={roof} />
      <path d="M0 92V70m0 1h20l-5 6 5 6H0" fill="#e9a23b" />
      <path d="M-14 260v-38a14 14 0 0 1 28 0v38z" fill="var(--d-door)" />
      {[-96, -66, 46, 76].map((at) => <path key={at} d={`M${at} 178h20v24h-20zM${at} 218h20v24h-20z`} fill="var(--d-window)" strokeWidth="1.500" />)}
      <path d="M-20 148h40v24h-40z" fill="var(--d-window)" strokeWidth="1.500" />
    </g>
  );
}

/** Both schools with the wall between them. An attack moves when it is sent, and its mark is the real reply. */
export function WallScene({ home, other, tries }: { home: School; other: School; tries: Try[] }) {
  return (
    <div className="school-sky relative overflow-hidden rounded-lg border-2 border-ink/80 dark:border-edge">
      <svg viewBox="0 0 1000 300" preserveAspectRatio="xMidYMax slice" aria-hidden="true" className="school-drawing block h-52 w-full sm:h-72 lg:h-[20.5rem]" stroke="var(--d-line)" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round">
        <path d="M-200 258c140-60 260-20 420-34s280-30 420-4 320 10 560 0v60H-200z" fill="var(--d-hill)" stroke="none" />
        <House x={230} roof="#0b7375" />
        <House x={770} roof="#8a4f7d" />
        <path d="M-600 258h2200v60H-600z" fill="var(--d-ground)" />
        {BRICKS.map(({ x, y, width }, at) => (
          <rect key={`${x} ${y}`} x={x} y={y} width={width} height="14" rx="1.500" className="brick" style={{ "--i": at } as React.CSSProperties} fill={at % 7 === 3 ? "#9c3a26" : at % 5 === 2 ? "#c4583f" : "#b5452f"} strokeWidth="1.200" />
        ))}
        <path d="M432 44h136v8H432z" fill="var(--d-shade)" />
        {tries.map((one, at) => {
          const y = 76 + at * 36;
          const done = one && one !== "flying" ? one : null;
          const x = one === "flying" ? 405 : done ? (done.blocked ? 405 : 640) : 290;
          return (
            <g key={at}>
              <g style={{ transform: `translate(${x}px, ${y}px)` }} className={`transition-[transform,opacity] duration-500 ease-page ${one === "flying" || (done && !done.blocked) ? "opacity-100" : "opacity-0"}`}>
                <path d="M26 0-8-12-1 0l-7 12Z" fill="#faf8f3" />
                <path d="M26 0H-1" />
              </g>
              {done?.blocked && (
                <g className="animate-settle">
                  <path d={`M440 ${y}l12-9-3 9 11-2-9 6 6 9-10-5-6 7Z`} fill="#faf8f3" strokeWidth="1.500" />
                  <rect x="352" y={y - 14} width="80" height="28" rx="3" fill="#faf8f3" />
                  <text x="392" y={y + 6.500} textAnchor="middle" stroke="none" fill="#14213d" fontSize="17" fontWeight="500" fontFamily="var(--font-plex)">
                    {at + 1}: {done.status ?? "SQL"}
                  </text>
                </g>
              )}
            </g>
          );
        })}
      </svg>
      <div className="flex justify-between gap-6 border-t-2 border-ink/80 bg-[#faf8f3] px-4 py-2 text-sm font-medium text-navy dark:border-edge">
        <p>{home.name}</p>
        <p className="text-right">{other.name}</p>
      </div>
    </div>
  );
}
