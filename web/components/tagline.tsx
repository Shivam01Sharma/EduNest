/**
 * "Every answer comes home." The last word has its own lettering: it lies in the nest of the logo,
 * and the bird sits on it. Every answer of EduNest goes back to the notice or record it came from.
 */
export function Tagline({ lines = false }: { lines?: boolean }) {
  return (
    <>
      <span className={lines ? "block animate-arrive" : ""}>Every answer </span>
      <span className={lines ? "block animate-arrive [--wait:100ms]" : ""}>
        comes{" "}
        <span className="home-word">
          home.
          <svg viewBox="0 0 200 110" aria-hidden="true">
            <g fill="none" strokeLinecap="round">
              <path pathLength={1} d="M5 58C20 92 60 103 102 103S182 90 196 56" stroke="currentColor" strokeWidth="6" />
              <path pathLength={1} d="M14 72c26 20 52 24 88 24s66-8 86-28" stroke="var(--marigold)" strokeWidth="3.500" />
              <path pathLength={1} d="M26 90c22 12 46 18 78 18s54-6 72-18" stroke="var(--marigold)" strokeWidth="2.500" />
              <path d="M8 64-1 57M192 64l9-8M24 84l-9 2M178 85l9 3" stroke="currentColor" strokeWidth="2.500" />
            </g>
            <g className="perched">
              <path transform="translate(92 19) scale(1.850)" d="M10.500 5.800c2 .7 3.600.4 4.700-.9.900-1.400 2.200-2.400 3.900-2.400 1.600 0 2.900 1 3.300 2.400l2.100.8-2.100 1c-.4 3.200-2.900 5.500-5.900 5.500-3.100 0-5.300-2.300-6-6.400Z" fill="var(--marigold)" />
            </g>
          </svg>
        </span>
      </span>
    </>
  );
}
