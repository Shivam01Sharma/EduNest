type Look = { className?: string; plays?: boolean };

/**
 * The EduNest symbol on a grid of 32: a nest, an open book and a small bird. The nest and the bird
 * take the colour of the text. With `plays` the nest draws itself once in a visit, the book settles
 * into it and the bird flies home. Inside `logo-hops` it flies a round when pointed at (globals.css).
 */
export function Symbol({ className = "size-9", plays = false }: Look) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true" className={`shrink-0 overflow-visible ${plays ? "logo-plays" : ""} ${className}`}>
      <path className="logo-nest" pathLength={1} d="M3 20C4 26 9 29.200 16 29.200S28 26 29 20" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
      <path className="logo-book" d="M14.600 24V15C11.600 11.800 8 10.800 3.500 10.800v8c4.800 0 8.600 1.300 11.100 5.200ZM17.400 24v-9c3-3.200 6.600-4.200 11.100-4.200v8c-4.800 0-8.600 1.300-11.100 5.200Z" fill="var(--marigold)" />
      <g className="logo-bird" fill="currentColor">
        <path d="M10.500 5.800c2 .7 3.600.4 4.700-.9.900-1.400 2.200-2.400 3.900-2.400 1.600 0 2.900 1 3.300 2.400l2.100.8-2.100 1c-.4 3.200-2.900 5.500-5.900 5.500-3.100 0-5.300-2.300-6-6.400Z" />
        <path className="logo-wing" d="M19.500 6C19.500 0 17-4 12-6c-1.500 5-.5 9 3 12.500Z" />
      </g>
    </svg>
  );
}

export function Wordmark({ plays = false }: { plays?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2.5 font-serif text-2xl font-semibold tracking-tight">
      <Symbol plays={plays} />
      EduNest
    </span>
  );
}
