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

export const Check = (p: Props) => <Icon {...p}><path d="m4 10.5 4 4 8-9" /></Icon>;
export const Flag = (p: Props) => <Icon {...p}><path d="M5 17.5v-15h10l-2.5 3.75L15 10H5" /></Icon>;
export const Close = (p: Props) => <Icon {...p}><path d="m5 5 10 10M15 5 5 15" /></Icon>;
export const Arrow = (p: Props) => <Icon {...p}><path d="M3.5 10h13m-5-5 5 5-5 5" /></Icon>;
export const Falling = (p: Props) => <Icon {...p}><path d="m3 5 5 5 3-3 6 7m0-5v5h-5" /></Icon>;
export const Rising = (p: Props) => <Icon {...p}><path d="m3 15 5-5 3 3 6-7m0 5V6h-5" /></Icon>;
export const Steady = (p: Props) => <Icon {...p}><path d="M3 10h14" /></Icon>;
export const Turn = (p: Props) => <Icon {...p}><path d="M7 4 3 8l4 4M3 8h9a5 5 0 0 1 0 10H9" /></Icon>;
export const Halt = (p: Props) => <Icon {...p}><path d="M4 10h12" /><circle cx="10" cy="10" r="7.5" /></Icon>;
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
      <path d="M7.700 20.500h16.600" stroke="#14213D" strokeWidth="1.300" />
      <circle cx="16" cy="27.500" r="2.500" fill="currentColor" />
    </svg>
  );
}
