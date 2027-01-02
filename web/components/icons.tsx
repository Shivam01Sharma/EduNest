type Props = { className?: string };

function Icon({ className = "size-4", children }: Props & { children: React.ReactNode }) {
  return (
    <svg
      viewBox="0 0 20 20"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className={`shrink-0 ${className}`}
    >
      {children}
    </svg>
  );
}

export const Check = (p: Props) => <Icon {...p}><path pathLength={1} d="m4 10.5 4 4 8-9" /></Icon>;
export const Flag = (p: Props) => <Icon {...p}><path d="M5 17.5v-15h10l-2.5 3.75L15 10H5" /></Icon>;
export const Close = (p: Props) => <Icon {...p}><path d="m5 5 10 10M15 5 5 15" /></Icon>;
export const Arrow = (p: Props) => <Icon {...p}><path d="M3.5 10h13m-5-5 5 5-5 5" /></Icon>;
export const Falling = (p: Props) => <Icon {...p}><path d="m3 5 5 5 3-3 6 7m0-5v5h-5" /></Icon>;
export const Rising = (p: Props) => <Icon {...p}><path d="m3 15 5-5 3 3 6-7m0 5V6h-5" /></Icon>;
export const Steady = (p: Props) => <Icon {...p}><path d="M3 10h14" /></Icon>;
export const Turn = (p: Props) => <Icon {...p}><path d="M7 4 3 8l4 4M3 8h9a5 5 0 0 1 0 10H9" /></Icon>;
export const Halt = (p: Props) => <Icon {...p}><path d="M4 10h12" /><circle cx="10" cy="10" r="7.5" /></Icon>;
export const Next = (p: Props) => <Icon {...p}><path d="m7.5 4 6 6-6 6" /></Icon>;
export const Calendar = (p: Props) => <Icon {...p}><path d="M3 5h14v12H3zM3 8.500h14M7 2.500V6m6-3.500V6" /></Icon>;
export const Marks = (p: Props) => <Icon {...p}><path d="M5 2.500h7.500l3 3v12H5zM8 11l1.500 1.500 3-3.500" /></Icon>;
export const Clock = (p: Props) => <Icon {...p}><circle cx="10" cy="10" r="7.500" /><path d="M10 5.500V10l3 2" /></Icon>;
export const Child = (p: Props) => <Icon {...p}><circle cx="10" cy="6.500" r="3.500" /><path d="M3.500 17.500c.5-4 3-6 6.500-6s6 2 6.500 6" /></Icon>;
export const People = (p: Props) => (
  <Icon {...p}>
    <circle cx="7.500" cy="7" r="3" />
    <path d="M2 16.500c.4-3.500 2.500-5 5.500-5s5.100 1.500 5.500 5M13 4.300a3 3 0 0 1 0 5.400m2 2.300c1.800.7 2.800 2.200 3 4.500" />
  </Icon>
);
export const Paper = (p: Props) => <Icon {...p}><path d="M4 2.500h12v15H4zM7 6.500h6M7 10h6m-6 3.500h3.500" /></Icon>;
export const Speak = (p: Props) => <Icon {...p}><path d="M3 3.500h14v10H9.500L6 17v-3.500H3zM7 8.500h.01m2.990 0h.01m2.990 0h.01" /></Icon>;
export const Home = (p: Props) => <Icon {...p}><path d="m2.500 9 7.500-6 7.500 6M5 7.500v9.500h10V7.500M8.500 17v-5h3v5" /></Icon>;
export const Room = (p: Props) => <Icon {...p}><path d="M2.500 3.500h15v9h-15zM6 16.500l1.500-4m6.500 4-1.500-4M6 7h5" /></Icon>;
export const BellLine = (p: Props) => <Icon {...p}><path d="M10 2.500V4m-6 11h12c-1.200-1-1.500-2-1.500-5.500C14.500 6 13 4 10 4S5.500 6 5.500 9.500C5.500 13 5.200 14 4 15Zm4.500 2.500h3" /></Icon>;
export const Half = (p: Props) => (
  <Icon {...p}>
    <circle cx="10" cy="10" r="7" />
    <path d="M10 3a7 7 0 0 1 0 14Z" fill="currentColor" />
  </Icon>
);

/** The school's hand bell. It rings once, softly, when `ring` is set. */
export function Bell({ className = "size-6", ring = false }: Props & { ring?: boolean }) {
  return (
    <svg
      viewBox="0 0 32 32"
      aria-hidden="true"
      className={`shrink-0 origin-top ${ring ? "animate-bell" : ""} ${className}`}
    >
      <path d="M14.5 2h3v8h-3z" fill="currentColor" />
      <path d="M16 8c-5 0-7.5 3.600-8 9l-.6 5.500c-.1 1-.7 1.700-1.900 2.500h21c-1.200-.8-1.800-1.500-1.900-2.500L24 17c-.5-5.400-3-9-8-9Z" fill="var(--marigold)" />
      <path d="M7.700 20.500h16.600" stroke="currentColor" strokeWidth="1.300" />
      <circle cx="16" cy="27.500" r="2.500" fill="currentColor" />
    </svg>
  );
}
export const Search = (p: Props) => <Icon {...p}><circle cx="9" cy="9" r="5.500" /><path d="m13 13 4 4" /></Icon>;
export const Eye = (p: Props) => <Icon {...p}><path d="M2 10c2-3.500 4.700-5.300 8-5.300s6 1.800 8 5.300c-2 3.500-4.700 5.300-8 5.300S4 13.500 2 10Z" /><circle cx="10" cy="10" r="2.300" /></Icon>;
export const Gear = (p: Props) => <Icon {...p}><path d="M3 6h7m4 0h3M3 14h3m4 0h7" /><circle cx="12" cy="6" r="2" /><circle cx="8" cy="14" r="2" /></Icon>;
export const Plus = (p: Props) => <Icon {...p}><path d="M10 4v12M4 10h12" /></Icon>;
export const Copy = (p: Props) => <Icon {...p}><path d="M7 7h9.500v9.500H7zM13 4.500V3.500H3.500V13h1" /></Icon>;
export const Print = (p: Props) => <Icon {...p}><path d="M6 7V3h8v4M6 14H3V7h14v7h-3M6 11.500h8V17H6z" /></Icon>;
export const Key = (p: Props) => <Icon {...p}><circle cx="6.500" cy="13.500" r="3.500" /><path d="m9 11 7.500-7.500M13 7l2.500 2.500" /></Icon>;
