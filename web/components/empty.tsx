const DRAWINGS = {
  nest: (
    <>
      <path d="M18 62c6 22 26 30 46 30s40-8 46-30c-28 9-64 9-92 0Z" fill="var(--wash)" />
      <path d="M24 72c24 9 56 9 80 0M32 82c20 7 44 7 64 0M12 58l12 8M116 58l-12 8M50 92l-8 8M78 92l8 8" />
      <path d="M46 62c0-12 6-18 12-18s11 7 11 19M70 63c1-9 5-14 10-14 6 0 9 6 9 12" fill="var(--sheet)" />
    </>
  ),
  board: (
    <>
      <path d="M14 20h100v70H14z" fill="var(--wash)" />
      <path d="M14 20h100v70H14zM30 90l-8 18M98 90l8 18" />
      <path d="M42 36h44v38H42z" fill="var(--sheet)" strokeDasharray="4 5" />
      <circle cx="64" cy="36" r="4" fill="var(--marigold)" />
    </>
  ),
  register: (
    <>
      <path d="M64 34C50 24 34 22 16 24v62c18-2 34 0 48 10 14-10 30-12 48-10V24c-18-2-34 0-48 10Z" fill="var(--sheet)" />
      <path d="M64 34v62M28 40c9 0 18 1 26 5M28 54c9 0 18 1 26 5M100 40c-9 0-18 1-26 5M100 54c-9 0-18 1-26 5" />
      <path d="M36 27v58" stroke="var(--margin)" />
    </>
  ),
};

/** Nothing here yet: a small drawing, what it means, and what to do next. */
export function Empty({ art, title, children }: { art: keyof typeof DRAWINGS; title: string; children: React.ReactNode }) {
  return (
    <div className="sheet flex flex-col items-center px-6 py-12 text-center">
      <svg viewBox="0 0 128 112" aria-hidden="true" className="w-32" fill="none" stroke="var(--ink)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        {DRAWINGS[art]}
      </svg>
      <p className="mt-5 font-serif text-2xl">{title}</p>
      <div className="mt-2 max-w-md leading-7 text-soft">{children}</div>
    </div>
  );
}
