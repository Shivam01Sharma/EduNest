type Part = { d: string; at?: number; fill?: string; className?: string } & Pick<React.SVGProps<SVGPathElement>, "stroke" | "strokeWidth" | "opacity">;

/** One line of the drawing. At the start of a day the lines draw themselves in the order of `at`. */
const Line = ({ at = 0, className = "", fill = "none", ...rest }: Part) => (
  <path pathLength={1} className={`draws ${className}`} style={{ "--i": at } as React.CSSProperties} fill={fill} {...rest} />
);

const WALL = "var(--d-fill)";
const TINT = "var(--d-tint)";
const GLASS = "var(--d-window)";
const ACCENT = "var(--marigold)";

/** One wing: a hipped roof, four windows and four arches. */
function Wing({ x, at }: { x: number; at: number }) {
  const bays = [0, 1, 2, 3].map((bay) => x + 29 + bay * 50.5);
  return (
    <g>
      <Line at={at} fill={WALL} d={`M${x} 226h210v214H${x}z`} />
      <Line at={at + 1} fill={TINT} d={`M${x - 12} 226l28-42h178l28 42z`} />
      <Line at={at + 2} strokeWidth="1.200" opacity="0.5" d={`M${x + 7} 198h196M${x - 3} 212h216M${x} 236h210M${x} 330h210M${x} 338h210`} />
      {bays.map((middle, bay) => (
        <g key={middle}>
          <Line at={at + 2 + bay} className="window" fill={GLASS} d={`M${middle - 14} 256h28v52h-28z`} />
          <Line at={at + 3 + bay} strokeWidth="1.200" d={`M${middle} 256v52M${middle - 14} 274h28M${middle - 19} 314h38`} />
          <Line at={at + 3 + bay} fill={TINT} d={`M${middle - 17} 440v-62a17 17 0 0 1 34 0v62`} />
        </g>
      ))}
    </g>
  );
}

function Tree({ x, y, r, at }: { x: number; y: number; r: number; at: number }) {
  const p = (dx: number, dy: number) => `${(x + dx * r).toFixed(1)} ${(y + dy * r).toFixed(1)}`;
  const s = (size: number) => `${(size * r).toFixed(1)} ${(size * r).toFixed(1)}`;
  return (
    <g>
      <Line at={at} d={`M${x} 440V${y + r * 0.1}M${x} ${y + r * 0.75}l${r * 0.34}-${r * 0.34}`} />
      <Line at={at + 1} fill={WALL} d={`M${p(-0.55, 0.62)}A${s(0.48)} 0 0 1 ${p(-0.78, -0.28)}A${s(0.5)} 0 0 1 ${p(0, -0.88)}A${s(0.5)} 0 0 1 ${p(0.78, -0.28)}A${s(0.48)} 0 0 1 ${p(0.55, 0.62)}Z`} />
      <Line at={at} d={`M${x} ${y + r * 0.62}V${y + r * 0.1}M${x} ${y + r * 0.45}l${r * 0.25}-${r * 0.25}`} strokeWidth="1.400" />
    </g>
  );
}

/** The bird of the logo with its wings open. Its middle is at 0, 0. */
function Bird() {
  return (
    <g stroke="none">
      <path d="M-18-3c5 1.500 9 1 12-2 2.500-3.500 6-6 10-6 4 0 7.500 2.500 8.500 6l5.500 2-5.500 2.500C11.500 7.500 5 13-2.500 13-10.500 13-16.500 7.500-18-3Z" fill="var(--d-line)" />
      <path className="wing" d="M5-1C5-12 0-20-9-24c-3 9-2 18 4 25Z" fill={ACCENT} />
    </g>
  );
}

/** The big tree where the birds live: one bird sits in the nest while the other two fly. */
function NestTree() {
  return (
    <g transform="translate(-74 0)">
      <Line at={4} fill={WALL} d="M-62 348C-98 344-106 300-76 284-88 248-46 222-18 240 2 214 48 226 50 258 78 270 76 318 46 328 38 352 4 356-10 344-26 358-50 358-62 348Z" />
      <Line at={5} strokeWidth="1.300" opacity="0.5" d="M-70 306q9-9 18 0M-46 272q9-9 18 0M-44 328q9-9 18 0M28 312q9-9 18 0M-2 262q7-7 14 0" />
      <Line at={4} fill={TINT} d="M-26 440c8-28 9-56 5-88l-21-27M8 440c-7-26-9-50-6-78l28-38M-21 352c6 8 15 9 23 0M-26 440q17-8 34 0" />
      <Line at={5} d="M-6 350v-40M2 362 30 322M34 318 22 288M24 326 50 292" />
      <g className="nest-bird">
        <path d="M14 262c6 1 10 0 14-4 3-6 8-9 14-9 6 0 11 3.500 12.500 9l8 3-8 3.500C52 276 44 284 33 284 22 284 15 275 14 262Z" fill="var(--d-line)" stroke="none" />
        <path className="nest-wing" d="M22 266c8-3 16-1 21 5-6 6-16 5-21-5Z" fill={ACCENT} stroke="none" />
        <circle cx="46" cy="257" r="1.700" fill={WALL} stroke="none" />
      </g>
      <path d="M0 276c4 22 18 31 36 31s32-9 36-31c-20 8-52 8-72 0Z" fill={WALL} stroke={ACCENT} strokeWidth="2.600" />
      <path d="M4 284c18 9 46 9 64 0M10 293c15 7 37 7 52 0M0 276l-8-4M72 276l8-5M8 288l-7 3M64 289l8 3M22 302l20-20M34 306l20-21M14 296l14-14" stroke={ACCENT} strokeWidth="1.700" />
    </g>
  );
}

const FLOCK = [
  { x: 400, y: 92, rx: 250, ry: 46, time: 13, from: 9.5, size: 0.9 },
];

/** The second bird takes a question from the nest to the school and brings the answer home. */
function Courier() {
  return (
    <g className="courier">
      <g className="courier-turn">
        <g transform="scale(1.200)"><Bird /></g>
        <g className="carries-answer">
          <path d="M-2 14h26v32H-2z" fill={WALL} strokeWidth="1.800" />
          <path d="M4 22h14M4 29h14" strokeWidth="1.500" />
          <path d="M4 37h10" stroke={ACCENT} strokeWidth="4" />
        </g>
      </g>
      <g className="carries-question">
        <path d="M12-58h34a9 9 0 0 1 9 9v14a9 9 0 0 1-9 9H30l-9 9v-9h-9a9 9 0 0 1-9-9v-14a9 9 0 0 1 9-9Z" fill={WALL} strokeWidth="1.800" />
        <path d="M23.500-46c1-7 12-6.500 11 .5-.6 3.500-5 3.500-5 7.500M29.500-33v.1" strokeWidth="2.800" />
      </g>
    </g>
  );
}

/** Each bird circles the tower: in front of it to the right, behind it to the left (globals.css). */
function Flock({ side }: { side: "front" | "back" }) {
  return FLOCK.map(({ x, y, rx, ry, time, from, size }) => (
    <g
      key={time}
      transform={`translate(${x} ${y})`}
      style={{ "--rx": `${rx}px`, "--ry": `${ry}px`, "--time": `${time}s`, "--from": `${-from}s` } as React.CSSProperties}
    >
      <g className="fly-x"><g className="fly-y"><g className={`fly-${side}`}>
        <g transform={side === "front" ? `scale(${size})` : `scale(${-size * 0.78} ${size * 0.78})`}><Bird /></g>
      </g></g></g>
    </g>
  ));
}

/**
 * Our school as a line drawing: one line colour, one accent, true verticals and equal bays. The colours
 * come from the hour (globals.css). `view` cuts out a part. One bird lives in the nest. `birds` adds the other two: one circles the
 * tower, one carries questions and answers; a
 * page that uses it needs the StillButton. It is a picture only, so it is hidden from readers.
 */
export function SchoolDrawing({ className = "", view = "0 -10 760 470", fit = "xMidYMax meet", birds = false }: { className?: string; view?: string; fit?: string; birds?: boolean }) {
  return (
    <svg viewBox={view} preserveAspectRatio={fit} aria-hidden="true" className={`school-drawing ${className}`} stroke="var(--d-line)" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" fill="none">
      <g className="deep-1" stroke={ACCENT}>
        <g className="sun">
          <circle cx="600" cy="92" r="34" fill={ACCENT} fillOpacity="0.16" />
          <path d="M600 42v-12M600 154v-12M650 92h12M538 92h12M635.400 56.600l8.500-8.500M556 136l8.500-8.500M635.400 127.400l8.500 8.500M556 48l8.500 8.500" />
        </g>
        <g className="moon">
          <path d="M622 112a32 32 0 1 1-26-50 26 26 0 0 0 26 50Z" fill={ACCENT} fillOpacity="0.16" />
          <path d="M520 40v10M515 45h10M690 60v8M686 64h8M170 60v10M165 65h10M60 120v8M56 124h8M-120 60v10M-125 65h10M880 120v10M875 125h10" strokeWidth="1.500" />
        </g>
      </g>
      <g className="deep-2" opacity="0.4" strokeWidth="1.600">
        {[[150, 116, 0.9], [700, 158, 0.75], [-150, 70, 1], [930, 84, 0.9]].map(([x, y, size]) => (
          <g key={x} className="cloud"><path transform={`translate(${x} ${y}) scale(${size})`} fill={WALL} d="M-44 20a15 15 0 0 1 2-30 24 24 0 0 1 43-9 19 19 0 0 1 32 9 15 15 0 0 1 5 30z" /></g>
        ))}
      </g>
      <g className="deep-3" strokeWidth="1.600">
        <path opacity="0.22" d="M-1500 400c300-90 480 20 760-30S-200 290-20 350s150 40 240 10M540 350c130-70 260-50 420 0s360-60 620-20 400 40 700 10" />
        <path opacity="0.35" d="M-1500 430c260-50 460 0 700-20s420-40 620 0 160 20 260 0M680 410c160-40 300 0 460 0s300-40 520 0 360 10 600 0" />
      </g>
      {birds && <Flock side="back" />}

      <Tree x={-212} y={364} r={40} at={6} />
      <NestTree />
      <Tree x={738} y={340} r={52} at={6} />
      <Tree x={812} y={366} r={38} at={7} />

      {/* Clock tower */}
      <Line at={4} fill={WALL} d="M346 64h68v130h-68z" />
      <Line at={5} fill={TINT} d="M334 64c20-8 36-22 46-42 10 20 26 34 46 42z" />
      <Line at={6} fill={TINT} d="M363 104V84a17 17 0 0 1 34 0v20zM340 104h80" />
      <Line at={6} d="M380 22V-4" />
      <path className="flag" d="M381-4c9-4 15 4 26 0v14c-11 4-17-4-26 0Z" fill={ACCENT} stroke="none" />
      <path className="tower-bell" d="M380 72v5c-7 0-9 5-9 11 0 6-1 8-3.500 10.500h25C390 96 389 94 389 88c0-6-2-11-9-11" fill={ACCENT} strokeWidth="1.400" />
      <Line at={7} fill={WALL} d="M380 112a12 12 0 1 0 .1 0M380 117v7l5 3" strokeWidth="1.600" />

      <Wing x={80} at={0} />
      <Wing x={470} at={2} />

      {/* Centre */}
      <Line at={1} fill={WALL} d="M290 192h180v248H290z" />
      <Line at={2} fill={WALL} d="M272 192 380 140l108 52z" />
      <Line at={4} strokeWidth="1.200" opacity="0.5" d="M296 186 380 146l84 40M290 200h180M302 200v240M458 200v240" />
      <path d="M377.500 184v-11c-5-5-12-6.500-20-6.500v10.500c8 0 15 1.500 20 7ZM382.500 184v-11c5-5 12-6.500 20-6.500v10.500c-8 0-15 1.500-20 7Z" fill={ACCENT} stroke="none" />
      {[330, 380, 430].map((x, bay) => (
        <g key={x}>
          <Line at={4 + bay} className="window" fill={GLASS} d={`M${x - 16} 266v-36a16 16 0 0 1 32 0v36z`} />
          <Line at={5 + bay} strokeWidth="1.200" d={`M${x} 214v52M${x - 16} 232h32M${x - 20} 272h40`} />
        </g>
      ))}
      {[159.5, 210, 260.5, 330, 380, 430, 499, 549.5, 600].map((x, at) => (
        <path key={x} className="reads" style={{ "--i": at } as React.CSSProperties} d={at > 2 && at < 6 ? `M${x - 16} 266v-36a16 16 0 0 1 32 0v36z` : `M${x - 14} 256h28v52h-28z`} fill={ACCENT} stroke="none" />
      ))}
      <path className="rings" d="M352 78q-8 12 0 24M342 72q-13 18 0 36M408 78q8 12 0 24M418 72q13 18 0 36" stroke={ACCENT} strokeWidth="2.400" />
      <Line at={5} fill={WALL} d="M312 286h136v26H312z" strokeWidth="1.500" />
      <text x="380" y="305" textAnchor="middle" stroke="none" fill="var(--d-line)" fontFamily="var(--font-fraunces)" fontWeight="600" fontSize="17" letterSpacing="0.500">EduNest</text>

      {/* Porch and door */}
      <Line at={5} d="M306 326h148M312 334h136M320 334v106M332 334v106M428 334v106M440 334v106" />
      <Line at={6} fill={TINT} d="M350 440v-62a30 30 0 0 1 60 0v62z" />
      <Line at={7} strokeWidth="1.300" d="M380 348v92M350 380h60M360 355l20 25 20-25M359 392h13v36h-13zM388 392h13v36h-13z" />
      <Line at={7} fill={WALL} d="M342 440h76v6h-76zM334 446h92v6h-92z" strokeWidth="1.500" />

      {/* The ground is one long line, with a low gate in it */}
      <path d="M-1500 440H286M474 440h1800" />
      <path d="M-1500 452H262M498 452h1800" opacity="0.3" strokeWidth="1.300" />
      <Line at={7} fill={WALL} d="M270 412h16v40h-16zM474 412h16v40h-16zM266 412h24M470 412h24" />
      <path d="M278 399a5 5 0 1 0 .1 0M482 399a5 5 0 1 0 .1 0" fill={ACCENT} strokeWidth="1.400" />
      {birds && <Flock side="front" />}
      {birds && <Courier />}
    </svg>
  );
}
