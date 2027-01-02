import { useId } from "react";

const LINE = "var(--d-line)";
const range = (length: number) => Array.from({ length }, (_, at) => at);

function Window({ x, y, h, order }: { x: number; y: number; h: number; order: number }) {
  return (
    <g>
      <path className="window" style={{ "--i": order } as React.CSSProperties} d={`M${x} ${y + h}V${y + 14}a14 14 0 0 1 28 0V${y + h}Z`} />
      <path d={`M${x + 14} ${y}v${h}M${x} ${y + 15}h28M${x} ${y + h * 0.66}h28`} strokeWidth="1.300" fill="none" />
      <path d={`M${x - 4} ${y + h}h36v4h-36z`} fill="var(--d-shade)" strokeWidth="1.300" />
      <path d={`M${x - 3} ${y + 14}a17 17 0 0 1 34 0`} strokeWidth="1" fill="none" />
    </g>
  );
}

/** A round crown made of leaf strokes, as a pen would fill it. */
function Tree({ x, y, r, nest = false }: { x: number; y: number; r: number; nest?: boolean }) {
  const puffs = [[0, -0.45, 0.62], [-0.58, 0, 0.55], [0.58, 0.02, 0.55], [-0.2, 0.32, 0.58], [0.3, 0.3, 0.5]] as const;
  return (
    <g>
      <path d={`M${x - 5} 446C${x - 3} ${y + r} ${x - 4} ${y + r * 0.6} ${x - 3} ${y}h7c0 ${r * 0.6} 1 ${r} 4 ${446 - y}Z`} fill="var(--d-door)" strokeWidth="1.500" />
      <g strokeWidth="1.800">{puffs.map(([dx, dy, size]) => <circle key={`${dx}${dy}`} cx={x + dx * r} cy={y + dy * r} r={size * r} fill="var(--d-tree)" />)}</g>
      <g stroke="none">{puffs.map(([dx, dy, size]) => <circle key={`${dx}${dy}`} cx={x + dx * r} cy={y + dy * r} r={size * r - 1} fill="var(--d-tree)" />)}</g>
      <path
        d={range(16).map((at) => {
          const turn = at * 2.4;
          const far = r * (0.22 + (at % 5) * 0.16);
          return `M${(x + Math.cos(turn) * far).toFixed(1)} ${(y + Math.sin(turn) * far * 0.8).toFixed(1)}q4-5 9-1`;
        }).join("")}
        stroke="var(--d-tree-2)"
        strokeWidth="2.200"
        fill="none"
      />
      {nest && (
        <g transform={`translate(${x - 13} ${y - 8})`}>
          <path d="M9 1c0-5 3-8 7-8 3 0 5 2 5.500 4l3.500 1.500-3.500 1.500c-.5 3-2 5-5 6Z" fill="#e9a23b" strokeWidth="1.200" />
          <path d="M0 2c2 8 7 10 13 10S24 10 26 2c-8 3-18 3-26 0Z" fill="var(--d-door)" strokeWidth="1.500" />
          <path d="M3 5c6 3 14 3 20 0M5 8c5 2 11 2 16 0" strokeWidth="1" fill="none" />
        </g>
      )}
    </g>
  );
}

function Pupil({ x, dress, bag }: { x: number; dress: string; bag: string }) {
  return (
    <g strokeWidth="1.300">
      <path d={`M${x - 3} 497v11M${x + 4} 497l2 11`} strokeWidth="2.500" />
      <path d={`M${x - 7} 499l3-22h8l4 22Z`} fill={dress} />
      <path d={`M${x - 10} 479h7v13h-5q-2 0-2-2Z`} fill={bag} />
      <circle cx={x + 1} cy="470" r="6.500" fill="#b98256" />
      <path d={`M${x - 6} 470c0-6 3-9 7-9s7 3 6.500 6c-4-2-7-1-9 1l-1 4Z`} fill="#14213d" />
    </g>
  );
}

/**
 * Our school, drawn in ink on paper with flat colours. The colours come from the hour (globals.css).
 * `view` cuts out a part of it, such as the gate. It is a picture only, so it is hidden from readers.
 */
export function SchoolDrawing({ className = "", view = "0 0 760 520", fit = "xMidYMax slice" }: { className?: string; view?: string; fit?: string }) {
  const id = useId().replace(/[^a-zA-Z0-9]/g, "");
  const tiles = `url(#t${id})`;
  const hatch = `url(#h${id})`;
  return (
    <svg
      viewBox={view}
      preserveAspectRatio={fit}
      aria-hidden="true"
      className={`school-drawing ${className}`}
      stroke={LINE}
      strokeWidth="2"
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      <defs>
        <pattern id={`t${id}`} width="14" height="9" patternUnits="userSpaceOnUse">
          <path d="M0 0a7 7 0 0 0 14 0" fill="none" stroke="var(--d-roof-2)" strokeWidth="1.600" />
        </pattern>
        <pattern id={`h${id}`} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(38)">
          <path d="M0 0v6" stroke={LINE} strokeWidth="0.900" opacity="0.35" />
        </pattern>
        {/* A hand is never quite straight. */}
        <filter id={`p${id}`} x="-5%" y="-5%" width="110%" height="110%">
          <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="7" />
          <feDisplacementMap in="SourceGraphic" scale="2.600" />
        </filter>
      </defs>

      <g stroke="none">
        <g className="moon" fill="#f3eee2">
          {[[40, 70], [150, 110], [250, 48], [300, 120], [505, 52], [640, 96], [712, 44], [-130, 90], [-260, 40], [-340, 130]].map(([x, y]) => <circle key={x} cx={x} cy={y} r="1.800" />)}
          <path d="M560 145a26 26 0 1 1-22-40 21 21 0 0 0 22 40Z" />
        </g>
        <g className="sun">
          <circle cx="548" cy="150" r="66" fill="#e9a23b" opacity="0.18" />
          <circle cx="548" cy="150" r="44" fill="#e9a23b" />
        </g>
        <g fill="var(--d-cloud)">
          <path d="M120 128c-16 0-16-20 0-20 2-16 26-20 34-6 12-8 28 0 26 12 16 0 14 14 0 14Z" opacity="0.9" />
          <path d="M628 74c-12 0-12-15 0-15 2-12 20-15 26-4 9-6 21 0 19 9 12 0 11 10 0 10Z" opacity="0.9" />
          <path d="M-210 168c-16 0-16-20 0-20 2-16 26-20 34-6 12-8 28 0 26 12 16 0 14 14 0 14Z" opacity="0.7" />
        </g>
        <path d="M-800 442V372C-640 320-520 372-400 350S-200 292-60 344 120 300 260 340s220-60 360-20 200-20 320 10 260-20 460 20v92Z" fill="var(--d-hill)" />
        <path d="M-800 442v-42c180-40 300 10 460-14s250-20 380 4 300 20 460-10 340-10 900 20v42Z" fill="var(--d-hill-2)" />
      </g>

      <g filter={`url(#p${id})`}>
        <Tree x={-38} y={372} r={34} />
        <Tree x={30} y={338} r={56} nest />
        <Tree x={733} y={346} r={50} />

        {/* Bell tower */}
        <path d="M350 156V80h60v76z" fill="var(--d-wall)" />
        <path d="M396 80h14v76h-14z" fill={hatch} stroke="none" />
        <path d="M360 156v-50a20 20 0 0 1 40 0v50z" fill="var(--d-shade)" />
        <path d="M344 80h72v7h-72z" fill="var(--d-shade)" strokeWidth="1.500" />
        <path d="M340 80c14-8 30-24 40-44 10 20 26 36 40 44z" fill="var(--d-roof)" />
        <path d="M340 80c14-8 30-24 40-44 10 20 26 36 40 44z" fill={tiles} />
        <path d="M380 36V12" />
        <path d="M380 13c8-4 14 4 24 0v13c-10 4-16-4-24 0Z" fill="#e9a23b" strokeWidth="1.500" />
      </g>
      <g className="tower-bell">
        <path d="M380 88v8c-8 0-11 6-11 14 0 7-1 11-4 14h30c-3-3-4-7-4-14 0-8-3-14-11-14" fill="#e9a23b" />
        <path d="M367 119h26" strokeWidth="1.300" />
        <circle cx="380" cy="128" r="3.500" fill={LINE} />
      </g>

      <g filter={`url(#p${id})`}>
        {/* Two wings */}
        <path d="M90 230h580v212H90z" fill="var(--d-wall)" />
        <path d="M90 231h580v11H90zM284 231h18v210h-18zM652 231h18v210h-18z" fill={hatch} stroke="none" />
        <path d="M74 232 98 200h564l24 32z" fill="var(--d-roof)" />
        <path d="M74 232 98 200h564l24 32z" fill={tiles} />
        <path d="M150 200v-20h20v20M590 200v-20h20v20" fill="var(--d-shade)" />
        <path d="M146 180h28M586 180h28" strokeWidth="4" />
        <path d="M90 326h580v8H90z" fill="var(--d-shade)" strokeWidth="1.500" />
        <path d="M90 418h580v24H90z" fill="var(--d-shade)" strokeWidth="1.500" />
        {/* Where the plaster has worn, the brick shows. */}
        <path
          d="M94 300h12M94 307h16M100 300v7M106 307v7M94 314h12M660 268h8M652 275h16M660 268v7M656 275v7M652 282h12M198 406h14M192 413h20M204 406v7M540 312h16M546 319h12M550 312v7"
          strokeWidth="1.200"
          opacity="0.65"
          fill="none"
        />
        {range(4).flatMap((at) => [
          <Window key={`a${at}`} x={110 + at * 46} y={254} h={48} order={at} />,
          <Window key={`b${at}`} x={110 + at * 46} y={350} h={54} order={at + 4} />,
          <Window key={`c${at}`} x={476 + at * 46} y={254} h={48} order={at + 11} />,
          <Window key={`d${at}`} x={476 + at * 46} y={350} h={54} order={at + 15} />,
        ])}
        {/* A creeper on the left corner */}
        <path d="M92 442c6-40-4-70 4-104s-2-60 6-96M96 372c12-6 14-16 26-20M94 318c10-2 10-10 20-12" stroke="var(--d-tree)" strokeWidth="3" fill="none" />
        <path
          d={[[90, 430], [100, 408], [88, 388], [104, 366], [120, 350], [90, 344], [102, 326], [112, 306], [92, 300], [104, 282], [94, 264], [106, 248]].map(([x, y]) => `M${x} ${y}c-7-2-8-9-2-12 6 1 8 8 2 12Z`).join("")}
          fill="var(--d-tree-2)"
          strokeWidth="1"
        />

        {/* Centre */}
        <path d="M302 192h156v250H302z" fill="var(--d-wall)" />
        <path d="M442 193h16v248h-16zM303 193h154v9H303z" fill={hatch} stroke="none" />
        <path d="M302 206h9v9h-9zm0 18h9v9h-9zm0 18h9v9h-9zm0 18h9v9h-9zm147-54h9v9h-9zm0 18h9v9h-9zm0 18h9v9h-9zm0 18h9v9h-9z" fill="var(--d-shade)" strokeWidth="1.200" />
        <path d="M286 194 380 138l94 56z" fill="var(--d-roof)" />
        <path d="M312 188 380 148l68 40z" fill="var(--d-wall)" strokeWidth="1.500" />
        <circle cx="380" cy="173" r="12" fill="#faf8f3" />
        <path d="M380 165v8l-5 4" stroke="#14213d" fill="none" />
        <Window x={319} y={214} h={46} order={8} />
        <Window x={366} y={214} h={46} order={9} />
        <Window x={413} y={214} h={46} order={10} />
        <path d="M306 282h148v26H306z" fill="var(--d-fence)" />
        <path d="M310 286h140v18H310z" fill="none" strokeWidth="0.900" />

        {/* Porch and door */}
        <path d="M308 318h144v10H308z" fill="var(--d-roof)" strokeWidth="1.500" />
        <path d="M316 328h10v114h-10zM434 328h10v114h-10z" fill="var(--d-wall)" />
        <path d="M313 434h16v8h-16zM431 434h16v8h-16zM314 328h14v6h-14zM432 328h14v6h-14z" fill="var(--d-shade)" strokeWidth="1.300" />
        <path d="M344 442v-66a36 36 0 0 1 72 0v66z" fill="var(--d-shade)" />
        <path d="M350 442v-66a30 30 0 0 1 60 0v66z" fill="var(--d-door)" />
        <path d="M350 378h60a30 30 0 0 0-60 0Z" fill="var(--d-window)" />
        <path d="M380 346v96M350 378h60M359 348l21 30 21-30M357 388h16v20h-16zM387 388h16v20h-16zM357 414h16v20h-16zM387 414h16v20h-16z" strokeWidth="1.300" fill="none" />
        <circle cx="376" cy="411" r="1.500" fill="#e9a23b" stroke="none" />
        <circle cx="384" cy="411" r="1.500" fill="#e9a23b" stroke="none" />

        {/* Yard */}
        <path d="M-900 442h2600v90H-900z" fill="var(--d-ground)" />
        <path d="M344 443h72l62 90H282z" fill="var(--d-path)" />
        <path d="M336 442h88v6h-88zM330 448h100v6H330z" fill="var(--d-shade)" strokeWidth="1.500" />
        <path d="M352 466h18m22 6h16m-60 14h20m22 4h24m-82 16h20m34 4h26" strokeWidth="1" opacity="0.6" />
        {[120, 168, 216, 262, 500, 546, 594, 640].map((x, at) => (
          <g key={x} strokeWidth="1.200">
            <path d={`M${x - 17} 458c-4-11 6-16 11-12 2-8 14-8 15 0 8-3 13 5 8 12Z`} fill="var(--d-tree)" />
            <path d={`M${x - 8} 451h.1m8-4h.1m7 5h.1`} stroke={at % 2 ? "#e9a23b" : "#fbe3b6"} strokeWidth="4" />
          </g>
        ))}
      </g>
      <text x="380" y="300.500" textAnchor="middle" stroke="none" fill="var(--d-text)" fontFamily="var(--font-fraunces)" fontWeight="600" fontSize="16" letterSpacing="0.500">
        EduNest
      </text>

      {/* The gate and its wall */}
      <g filter={`url(#p${id})`}>
        <path d="M-900 460H290v48H-900zM470 460h1230v48H470z" fill="var(--d-fence)" />
        <path d="M-900 460H290v7H-900zM470 460h1230v7H470z" fill="var(--d-shade)" strokeWidth="1.500" />
        <path
          d={range(62).flatMap((at) => {
            const x = at < 42 ? 276 - at * 28 : 486 + (at - 42) * 28;
            return [`M${x} 474h12v22h-12z`];
          }).join("")}
          fill="var(--d-ground)"
          strokeWidth="1"
        />
      </g>
      {[["leaf-left", 312], ["leaf-right", 380]].map(([name, from]) => {
        const x = Number(from);
        return (
          <g key={name} className={String(name)} fill="none">
            <path d={name === "leaf-left" ? `M${x} 428q40-2 68-22` : `M${x} 406q28 20 68 22`} />
            <path d={`M${x} 438h68M${x} 494h68${range(6).map((at) => `M${x + 6 + at * 11} ${name === "leaf-left" ? 424 - at * 3 : 408 + at * 3}V500`).join("")}`} />
            <path d={range(5).map((at) => `M${x + 11.500 + at * 11} 466a4 5 0 1 0 .1 0`).join("")} strokeWidth="1.300" />
          </g>
        );
      })}
      <g filter={`url(#p${id})`}>
        {[288, 448].map((x) => (
          <g key={x}>
            <path d={`M${x} 406h24v106h-24z`} fill="var(--d-wall)" />
            <path d={`M${x + 16} 406h8v106h-8z`} fill={hatch} stroke="none" />
            <path d={`M${x + 5} 420h14v40h-14z`} fill="var(--d-shade)" strokeWidth="1.200" />
            <path d={`M${x - 5} 397h34v10h-34z`} fill="var(--d-roof)" />
            <path d={`M${x + 5} 397l2-15h10l2 15Z`} className="window" style={{ "--i": 0 } as React.CSSProperties} />
            <path d={`M${x + 3} 382h18l-9-8z`} fill={LINE} />
          </g>
        ))}
        <Pupil x={352} dress="#2f5bd8" bag="#e9a23b" />
        <Pupil x={374} dress="#0b7375" bag="#8a4f7d" />
      </g>
      <g className="bird-lands" strokeWidth="1.300">
        <path d="M449 366c3 1 6 0 8-3 2-3 4-5 7-5 3 0 5.500 2 6 4.500l4 1.500-4 1.800c-.8 5.500-5 9-10 9-6 0-10-3-11-8.800Z" fill="#e9a23b" />
        <path className="wing" d="M454 367c4-1 8 0 11 3-4 3-8 2-11-3Z" fill="#faf8f3" />
        <circle cx="465.500" cy="362" r="0.900" fill={LINE} stroke="none" />
      </g>
    </svg>
  );
}
