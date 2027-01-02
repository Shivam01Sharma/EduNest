const range = (length: number) => Array.from({ length }, (_, at) => at);
const order = (at: number) => ({ "--i": at }) as React.CSSProperties;

/** A tall window: glass in two tones, white bars, a sill. `x` is its middle. */
function Window({ x, y, w = 32, h, at, arch = false }: { x: number; y: number; w?: number; h: number; at: number; arch?: boolean }) {
  const [left, r] = [x - w / 2, w / 2];
  const shape = arch ? `M${left} ${y + h}V${y + r}a${r} ${r} 0 0 1 ${w} 0V${y + h}Z` : `M${left} ${y}h${w}v${h}h${-w}Z`;
  const top = arch ? y + r : y + h * 0.3;
  return (
    <g>
      <path d={shape} className="window" style={order(at)} stroke="var(--d-trim)" strokeWidth="5" />
      <path d={`M${left} ${y + h}v${-h * 0.42}L${left + w} ${top + 3}V${y + h}Z`} fill="var(--d-glass-2)" stroke="none" opacity="0.55" />
      <path d={`M${x} ${y}v${h}M${left} ${top}h${w}`} stroke="var(--d-trim)" strokeWidth="2.200" />
      <path d={shape} fill="none" strokeWidth="1.200" />
      <path d={`M${left - 5} ${y + h}h${w + 10}v5h${-w - 10}z`} fill="var(--d-trim)" strokeWidth="1.200" />
    </g>
  );
}

/** One wing: a hipped roof, four bays of windows and an open corridor of arches below. */
function Wing({ x, first }: { x: number; first: number }) {
  const bays = range(4).map((at) => x + 27 + at * 52);
  return (
    <g>
      <path d={`M${x} 226h210v214H${x}z`} fill="var(--d-wall)" />
      <path d={`M${x - 14} 226 ${x + 16} 180h178l30 46z`} fill="var(--d-roof)" />
      <path d={`M${x + 9} 191h192M${x + 2} 202h206M${x - 6} 214h222`} stroke="var(--d-roof-2)" strokeWidth="2" />
      <path d={`M${x + 14} 175h182v6H${x + 14}z`} fill="var(--d-roof-2)" strokeWidth="1.200" />
      <path d={`M${x - 8} 226h226v9H${x - 8}z`} fill="var(--d-trim)" strokeWidth="1.200" />
      {range(5).map((at) => <path key={at} d={`M${x + at * 50.5} 235h8v91h-8z`} fill="var(--d-accent)" strokeWidth="1" />)}
      <path d={`M${x - 4} 326h218v10H${x - 4}z`} fill="var(--d-trim)" strokeWidth="1.200" />
      <path d={`M${x} 336h210v5H${x}z`} fill="#f5a524" stroke="none" />
      {bays.map((middle, at) => (
        <g key={middle}>
          <Window x={middle + 2} y={249} h={60} at={first + at} />
          {/* The corridor: a door or a window of the classroom behind, in shade. */}
          <path d={`M${middle - 17} 432v-56a19 19 0 0 1 38 0v56z`} fill="var(--d-inside)" />
          {at % 2 ? (
            <path d={`M${middle - 9} 432v-44h22v44z`} fill="var(--d-door)" strokeWidth="1" />
          ) : (
            <path d={`M${middle - 9} 388h22v22h-22z`} className="window" style={order(first + at + 2)} stroke="var(--d-trim)" strokeWidth="2.500" />
          )}
          <path d={`M${middle - 21} 432v-56a23 23 0 0 1 46 0v56`} fill="none" stroke="var(--d-accent)" strokeWidth="4" />
        </g>
      ))}
      <path d={`M${x - 4} 430h218v10H${x - 4}z`} fill="var(--d-shade)" strokeWidth="1.200" />
    </g>
  );
}

/** Round crowns in three tones, without an outline. A gulmohar is the same tree in flower. */
function Tree({ x, y, r, flower = false }: { x: number; y: number; r: number; flower?: boolean }) {
  const [low, mid, high] = flower ? ["var(--d-flower-2)", "var(--d-flower)", "var(--d-flower-3)"] : ["var(--d-tree)", "var(--d-tree-2)", "var(--d-tree-3)"];
  return (
    <g stroke="none">
      <path d={`M${x - 4} 446l1-${446 - y}h6l1 ${446 - y}z`} fill="var(--d-trunk)" />
      <path d={`M${x} ${y + r * 1.1}l${r * 0.5}-${r * 0.5}M${x} ${y + r * 0.9}l-${r * 0.5}-${r * 0.5}`} stroke="var(--d-trunk)" strokeWidth="4" />
      {[[-0.55, 0.2, 0.62], [0.55, 0.2, 0.62], [0, -0.3, 0.78]].map(([dx, dy, size]) => <circle key={dx} cx={x + dx! * r} cy={y + dy! * r} r={size! * r} fill={low} />)}
      {[[-0.6, 0.06, 0.46], [0.44, 0.04, 0.5], [-0.06, -0.42, 0.58]].map(([dx, dy, size]) => <circle key={dx} cx={x + dx! * r} cy={y + dy! * r} r={size! * r} fill={mid} />)}
      {[[-0.7, -0.08, 0.18], [0.36, -0.14, 0.24], [-0.2, -0.62, 0.28]].map(([dx, dy, size]) => <circle key={dx} cx={x + dx! * r} cy={y + dy! * r} r={size! * r} fill={high} />)}
    </g>
  );
}

function Pupil({ x, dress, bag, hair = false }: { x: number; dress: string; bag: string; hair?: boolean }) {
  return (
    <g stroke="none">
      <path d={`M${x - 3} 490v13M${x + 4} 490l2 13`} stroke="#14213d" strokeWidth="3" />
      <path d={`M${x - 8} 494l3-24q5-4 10 0l4 24Z`} fill={dress} />
      <rect x={x - 12} y="472" width="9" height="15" rx="3" fill={bag} />
      <circle cx={x + 1} cy="462" r="7" fill="#c68a5c" />
      <path d={`M${x - 6.500} 463c-1-7 3-10.500 8-10.500s8 3.500 7 7.500c-4-2.500-8-2-10 .5l-1 4Z`} fill="#2a1c17" />
      {hair && <path d={`M${x - 5} 462q-6 4-4 11`} stroke="#2a1c17" strokeWidth="3.500" fill="none" />}
    </g>
  );
}

/** The bird of the logo with its wings open. Its middle is at 0, 0. */
function Bird({ body, wing }: { body: string; wing: string }) {
  return (
    <g stroke="none">
      <path className="wing" d="M4-3C2-13-4-19-13-21c-1 9 1 16 8 20Z" fill={wing} opacity="0.75" />
      <path d="M-18-3c5 1.500 9 1 12-2 2.500-3.500 6-6 10-6 4 0 7.500 2.500 8.500 6l5.500 2-5.500 2.500C11.500 7.500 5 13-2.500 13-10.500 13-16.500 7.500-18-3Z" fill={body} />
      <path className="wing" d="M5-1C5-12 0-20-9-24c-3 9-2 18 4 25Z" fill={wing} />
      <circle cx="6.500" cy="-5.500" r="1.400" fill="#14213d" />
    </g>
  );
}

const FLOCK = [
  { body: "#f5a524", wing: "#ffd27a", x: 380, y: 128, rx: 300, ry: 62, time: 15, from: 2, size: 1 },
  { body: "#ffffff", wing: "#9cc8ff", x: 390, y: 96, rx: 215, ry: 44, time: 12, from: 8.5, size: 0.72 },
  { body: "#f2603c", wing: "#ffb199", x: 372, y: 158, rx: 365, ry: 50, time: 19, from: 15, size: 0.82 },
];

/** Each bird circles the tower: in front of it to the right, behind it to the left (globals.css). */
function Flock({ side }: { side: "front" | "back" }) {
  return FLOCK.map(({ body, wing, x, y, rx, ry, time, from, size }) => (
    <g
      key={body}
      transform={`translate(${x} ${y})`}
      style={{ "--rx": `${rx}px`, "--ry": `${ry}px`, "--time": `${time}s`, "--from": `${-from}s` } as React.CSSProperties}
    >
      <g className="fly-x"><g className="fly-y"><g className={`fly-${side}`}>
        <g transform={side === "front" ? `scale(${size})` : `scale(${-size * 0.78} ${size * 0.78})`}><Bird body={body} wing={wing} /></g>
      </g></g></g>
    </g>
  ));
}

const PLAN = [
  "M80 440V226h210M290 440h-210M66 226l30-46h178M470 226h210v214H470M694 226l-30-46H486",
  "M290 440V190h180v250zM276 190l104-50 104 50zM344 158V64h72v94M334 64l46-42 46 42z",
  "M80 331h210M470 331h210M132 226v214M184 226v214M236 226v214M522 226v214M574 226v214M626 226v214M352 440v-62a28 28 0 0 1 56 0v62",
  "M80 462h600M80 456v12M290 456v12M470 456v12M680 456v12M712 440V22M706 440h12M706 226h12M706 22h12",
];

/**
 * Our school as an architect would show it: true verticals, equal bays, flat bright colours. The
 * colours come from the hour (globals.css). `view` cuts out a part. `birds` lets the flock circle the
 * tower; a page that uses it needs the StillButton. It is a picture only, so it is hidden from readers.
 */
export function SchoolDrawing({ className = "", view = "0 0 760 520", fit = "xMidYMax slice", birds = false }: { className?: string; view?: string; fit?: string; birds?: boolean }) {
  return (
    <svg
      viewBox={view}
      preserveAspectRatio={fit}
      aria-hidden="true"
      className={`school-drawing ${className}`}
      stroke="var(--d-line)"
      strokeWidth="1.500"
      strokeLinejoin="round"
      strokeLinecap="round"
      fill="none"
    >
      <g stroke="none">
        <g className="deep-1">
        <g className="moon" fill="#fff7df">
          {[[40, 70], [150, 110], [250, 48], [300, 120], [505, 52], [640, 96], [712, 44], [-130, 90], [-260, 40], [-340, 130], [-460, 70], [-600, 110]].map(([x, y], at) => <circle key={x} cx={x} cy={y} r={at % 3 ? 1.5 : 2.4} />)}
          <circle cx="590" cy="96" r="58" opacity="0.08" />
          <circle cx="590" cy="96" r="42" opacity="0.1" />
          <circle cx="590" cy="96" r="27" />
          <path d="M580 84a5 5 0 1 0 .1 0M598 101a7 7 0 1 0 .1 0M583 106a3 3 0 1 0 .1 0" fill="#ecdcae" />
        </g>
        <g className="sun">
          {[150, 112, 78].map((r, at) => <circle key={r} cx="572" cy="128" r={r} fill="#fff3c4" opacity={0.22 + at * 0.14} />)}
          <circle cx="572" cy="128" r="46" fill="#ffc53d" />
        </g>
        </g>
        <g fill="var(--d-cloud)" className="deep-2">
          {[[96, 116, 1, 1], [640, 62, 0.8, 0.95], [-90, 44, 0.8, 0.85], [-560, 30, 0.7, 0.7], [214, 54, 0.55, 0.8], [840, 150, 1, 0.9]].map(([x, y, size, seen]) => (
            <g key={x} className="cloud"><path transform={`translate(${x} ${y}) scale(${size})`} opacity={seen} d="M-44 20a15 15 0 0 1 2-30 24 24 0 0 1 43-9 19 19 0 0 1 32 9 15 15 0 0 1 5 30z" /></g>
          ))}
        </g>
        <path d="M-2700 502V360l260-80 210 60 250-110 280 120 220-70 240 80 190-60 150 30l130-62 120 54 150-96 170 92 130-60 150 74 130-104 150 96 120-50 170 78 140-96 190 88 150-60 200 70 300-60v260z" fill="var(--d-far)" className="deep-2" />
        <path d="M-2700 502v-130c260-50 420 20 700-10s340-30 560 0 340 20 540 10c200-60 330 10 500-20s250-60 400-20 210-40 360-20 250-50 420-16 250 30 400 0 300 0 520 20v170z" fill="var(--d-hill)" className="deep-3" />
        <path d="M-2700 446v-40c300-20 500 20 800 0s600-10 1000 2c180-34 300 14 460-10s250-18 380 4 300 12 460-12 340-4 1300 16v40z" fill="var(--d-hill-2)" />
      </g>
      {birds && <Flock side="back" />}

      <g className="plan">{PLAN.map((d, at) => <path key={d} d={d} pathLength={1} style={order(at)} />)}</g>

      <g className="built">
        <Tree x={-52} y={350} r={46} flower />
        <Tree x={24} y={330} r={60} />
        <Tree x={748} y={338} r={56} flower />
        <Tree x={826} y={356} r={46} />

        {/* Clock tower */}
        <path d="M344 64h72v130h-72z" fill="var(--d-wall)" />
        <path d="M402 64h14v130h-14z" fill="var(--d-shade)" stroke="none" />
        <path d="M344 64h72v130h-72z" />
        <path d="M362 106V86a18 18 0 0 1 36 0v20z" fill="var(--d-inside)" />
        <path d="M338 106h84v6h-84z" fill="var(--d-accent)" strokeWidth="1.200" />
        <path d="M334 64c20-8 36-22 46-42 10 20 26 34 46 42z" fill="var(--d-roof)" />
        <path d="M380 22c10 20 26 34 46 42h-30c-8-12-13-26-16-42Z" fill="var(--d-roof-2)" stroke="none" />
        <path d="M334 64h92v6h-92z" fill="var(--d-trim)" strokeWidth="1.200" />
        <path d="M380 22V-4" strokeWidth="2" />
        <path className="flag" d="M381-4c9-4 15 4 26 0v14c-11 4-17-4-26 0Z" fill="#f5a524" strokeWidth="1" />
        <g className="tower-bell">
          <path d="M380 72v5c-7 0-9 5-9 11 0 6-1 8-3.500 10.500h25C390 96 389 94 389 88c0-6-2-11-9-11" fill="#f5a524" strokeWidth="1.200" />
          <circle cx="380" cy="101" r="2.600" fill="var(--d-line)" stroke="none" />
        </g>
        <circle cx="380" cy="128" r="13" fill="#ffffff" stroke="var(--d-roof)" strokeWidth="3" />
        <path d="M380 120v8l5 3" stroke="#14213d" strokeWidth="1.800" />

        <Wing x={80} first={0} />
        <Wing x={470} first={9} />

        {/* Centre */}
        <path d="M290 190h180v250H290z" fill="var(--d-accent)" />
        <path d="M278 226h12v214h-12zM470 226h12v214h-12z" fill="var(--d-line)" stroke="none" opacity="0.14" />
        <path d="M290 190h12v250h-12zM458 190h12v250h-12z" fill="var(--d-trim)" strokeWidth="1.200" />
        <path d="M274 190 380 140l106 50z" fill="var(--d-trim)" />
        <path d="M270 190 380 138l110 52-6 6-104-49-104 49z" fill="var(--d-roof)" />
        <path d="M284 190h192v8H284z" fill="var(--d-trim)" strokeWidth="1.200" />
        {/* The open book of the logo */}
        <path d="M377.500 185v-11c-5-5-12-6.500-20-6.500v10.500c8 0 15 1.500 20 7ZM382.500 185v-11c5-5 12-6.500 20-6.500v10.500c-8 0-15 1.500-20 7Z" fill="#f5a524" strokeWidth="1" />
        {[327, 380, 433].map((x, at) => <Window key={x} x={x} y={210} w={36} h={58} at={at + 4} arch />)}
        <path d="M306 284h148v28H306z" fill="var(--d-roof)" />
        <path d="M310 288h140v20H310z" stroke="#ffffff" strokeWidth="1" opacity="0.6" />

        {/* Porch */}
        <path d="M312 332h136v108H312z" fill="var(--d-inside)" />
        <path d="M350 440v-64a30 30 0 0 1 60 0v64z" fill="var(--d-trim)" />
        <path d="M355 440v-64a25 25 0 0 1 50 0v64z" className="window" style={order(8)} />
        <path d="M355 384h50v56h-50z" fill="var(--d-door)" />
        <path d="M380 351v89M362 358l18 26 18-26M361 391h13v20h-13zM386 391h13v20h-13zM361 417h13v17h-13zM386 417h13v17h-13z" stroke="var(--d-trim)" strokeWidth="1.400" />
        {[318, 428].map((x) => (
          <g key={x}>
            <path d={`M${x} 336h14v104h-14z`} fill="var(--d-trim)" />
            <path d={`M${x + 9} 342h5v90h-5z`} fill="var(--d-shade)" stroke="none" />
            <path d={`M${x - 3} 332h20v8h-20zM${x - 3} 432h20v8h-20z`} fill="var(--d-trim)" strokeWidth="1.200" />
          </g>
        ))}
        <path d="M304 322h152v11H304z" fill="var(--d-trim)" />
        <path d="M304 318h152v5H304z" fill="#f5a524" strokeWidth="1" />
      </g>
      <text className="built" x="380" y="304" textAnchor="middle" stroke="none" fill="#ffffff" fontFamily="var(--font-fraunces)" fontWeight="600" fontSize="18" letterSpacing="0.500">
        EduNest
      </text>

      {/* Lawn, steps, path and flower beds */}
      <path d="M-2700 440h4500v90H-2700z" fill="var(--d-ground)" stroke="none" />
      <path d="M-2700 440h3030v8H-2700zM430 440h1370v8H430z" fill="var(--d-hill-2)" stroke="none" opacity="0.7" />
      <path d="M326 452h108l60 78H266z" fill="var(--d-path)" stroke="none" />
      <path d="M344 440h72v5h-72zM336 445h88v5h-88zM328 450h104v6H328z" fill="var(--d-trim)" strokeWidth="1" />
      <g stroke="none">
        {[96, 148, 200, 252, 508, 560, 612, 664].map((x, at) => (
          <g key={x}>
            <path d={`M${x - 20} 456a10 10 0 0 1 9-14 13 13 0 0 1 23 0 10 10 0 0 1 8 14z`} fill="var(--d-tree-2)" />
            {[[-11, 449], [-2, 444], [7, 450], [13, 447]].map(([dx, y]) => <circle key={dx} cx={x + dx!} cy={y} r="2.600" fill={["#ff6fa5", "#ffc53d", "#ffffff"][at % 3]} />)}
          </g>
        ))}
      </g>
      <Pupil x={352} dress="#2f5bd8" bag="#f5a524" />
      <Pupil x={376} dress="#f2603c" bag="#12a594" hair />
      <Pupil x={408} dress="#12a594" bag="#96397f" />

      {/* A low gate in a hedge */}
      <g stroke="none">
        <path d="M-2700 480H286v28H-2700zM474 480h1326v28H474z" fill="var(--d-tree)" />
        <path d={range(172).map((at) => { const x = at < 120 ? 274 - at * 25 : 486 + (at - 120) * 25; return `M${x - 14} 484a14 12 0 0 1 28 0z`; }).join("")} fill="var(--d-tree-2)" />
      </g>
      {[["leaf-left", 306], ["leaf-right", 380]].map(([name, from]) => (
        <path key={name} className={String(name)} d={`M${from} 480h74M${from} 502h74${range(7).map((at) => `M${Number(from) + 4 + at * 11} 476v30`).join("")}`} stroke="var(--d-trim)" strokeWidth="3" />
      ))}
      {[286, 454].map((x) => (
        <g key={x}>
          <path d={`M${x} 462h20v50h-20z`} fill="var(--d-accent)" />
          <path d={`M${x - 4} 456h28v8h-28z`} fill="var(--d-trim)" strokeWidth="1.200" />
          <circle cx={x + 10} cy="449" r="7" fill="#ffd66b" strokeWidth="1.200" />
        </g>
      ))}
      {birds && <Flock side="front" />}
    </svg>
  );
}
