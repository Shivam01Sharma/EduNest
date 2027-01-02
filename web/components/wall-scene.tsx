import type { School, WallResult } from "@/lib/types";

export type Try = "flying" | WallResult | undefined;

const ROWS = 13;
const BRICKS = Array.from({ length: ROWS }, (_, row) =>
  (row % 2 ? [[440, 20], [462, 38], [502, 38], [542, 18]] : [[440, 38], [480, 38], [520, 40]]).map(([x, width]) => ({ x: x!, width: width!, y: 242 - row * 16 })),
).flat();

function House({ x, cloth }: { x: number; cloth: number }) {
  const roof = "var(--cloth)";
  return (
    <g data-cloth={cloth} transform={`translate(${x} 0)`} stroke={roof} fill="var(--d-fill)">
      <path d="M-110 150h220v108h-220z" />
      <path d="M-122 150-100 122h200l22 28z" fill={roof} fillOpacity="0.14" />
      <path d="M-34 126h68v132h-68z" />
      <path d="M-46 126 0 92l46 34z" fill={roof} fillOpacity="0.14" />
      <path d="M0 92V70" />
      <path d="M0 70h20l-5 6 5 6H0" fill="var(--marigold)" stroke="none" />
      <path d="M-14 258v-36a14 14 0 0 1 28 0v36M0 208v50" />
      {[-96, -66, 46, 76].map((at) => <path key={at} d={`M${at} 178h20v24h-20zM${at} 218h20v24h-20z`} fill="var(--d-window)" strokeWidth="1.500" />)}
      <path d="M-20 146h40v24h-40zM0 146v24" fill="var(--d-window)" strokeWidth="1.500" />
    </g>
  );
}

/** Both schools with the wall between them. An attack moves when it is sent, and its mark is the real reply. */
export function WallScene({ home, other, tries }: { home: School; other: School; tries: Try[] }) {
  return (
    <div className="school-sky relative overflow-hidden rounded-2xl shadow-[0_26px_50px_-28px_rgb(var(--shade)/0.7)]">
      <svg viewBox="0 0 1000 300" preserveAspectRatio="xMidYMax slice" aria-hidden="true" className="school-drawing block h-52 w-full sm:h-72 lg:h-[20.5rem]" stroke="var(--d-line)" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round">
        <path d="M-600 240c240-70 460-20 820-16s280-30 420-4 320 10 960 0" fill="none" opacity="0.25" />
        <House x={230} cloth={1} />
        <House x={770} cloth={2} />
        <path d="M-600 258h2200" />
        {BRICKS.map(({ x, y, width }, at) => (
          <rect key={`${x} ${y}`} x={x} y={y} width={width} height="14" rx="1.500" className="brick" style={{ "--i": at } as React.CSSProperties} fill={at % 5 === 2 ? "var(--brick-wash)" : "var(--d-fill)"} stroke="var(--brick)" strokeWidth="1.500" />
        ))}
        <path d="M432 42h136v8H432z" fill="var(--d-fill)" stroke="var(--brick)" />
        {tries.map((one, at) => {
          const y = 76 + at * 36;
          const done = one && one !== "flying" ? one : null;
          const x = one === "flying" ? 405 : done ? (done.blocked ? 405 : 640) : 290;
          return (
            <g key={at}>
              <g style={{ transform: `translate(${x}px, ${y}px)` }} className={`transition-[transform,opacity] duration-500 ease-page ${one === "flying" || (done && !done.blocked) ? "opacity-100" : "opacity-0"}`}>
                <path d="M26 0-8-12-1 0l-7 12Z" fill="var(--sheet)" />
                <path d="M26 0H-1" />
              </g>
              {done?.blocked && (
                <g className="animate-settle">
                  <path d={`M440 ${y}l12-9-3 9 11-2-9 6 6 9-10-5-6 7Z`} fill="var(--sheet)" strokeWidth="1.500" />
                  <rect x="352" y={y - 14} width="80" height="28" rx="3" fill="var(--sheet)" />
                  <text x="392" y={y + 6.500} textAnchor="middle" stroke="none" fill="var(--ink)" fontSize="17" fontWeight="500" fontFamily="var(--font-plex)">
                    {at + 1}: {done.status ?? "SQL"}
                  </text>
                </g>
              )}
            </g>
          );
        })}
      </svg>
      <div className="flex justify-between gap-6 border-t border-rule bg-sheet px-4 py-2.5 text-sm font-medium">
        <p>{home.name}</p>
        <p className="text-right">{other.name}</p>
      </div>
    </div>
  );
}
