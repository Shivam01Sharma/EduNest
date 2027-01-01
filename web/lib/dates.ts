const ZONE = "Asia/Kolkata";

/** "2026-12-18" or a full time becomes "18 Dec 2026", in the schools' time zone. */
export function shortDate(value: string): string {
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: ZONE,
  }).format(new Date(value));
}

export function longDate(value: string | Date): string {
  return new Intl.DateTimeFormat("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
    timeZone: ZONE,
  }).format(new Date(value));
}
