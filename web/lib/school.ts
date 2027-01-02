import type { Audience, ClassRow } from "./types";

export const className = (one: ClassRow) => `${one.grade}-${one.section}`;

export function counted(number: number, one: string, many = `${one}s`): string {
  return `${number} ${number === 1 ? one : many}`;
}

/** Who a notice is for, in words: "Parents of 9-A", "Everyone". */
export function readers(audience: Audience, place?: string): string {
  const who = { all: "Everyone", teachers: "Teachers", parents: "Parents" }[audience];
  return place ? `${who}${audience === "all" ? " in " : " of "}${place}` : who;
}

/** 1 for Monday to 7 for Sunday, where the schools are. */
export function weekdayToday(now = new Date()): number {
  const name = new Intl.DateTimeFormat("en-GB", { weekday: "short", timeZone: "Asia/Kolkata" }).format(now);
  return ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].indexOf(name) + 1;
}

/** Minutes since midnight, where the schools are. */
export function minuteToday(now = new Date()): number {
  const [hour, minute] = new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
    timeZone: "Asia/Kolkata",
  })
    .format(now)
    .split(":");
  return Number(hour) * 60 + Number(minute);
}

/** "13:05:00" is minute 785 of the day. */
export const minuteOf = (time: string) => Number(time.slice(0, 2)) * 60 + Number(time.slice(3, 5));

/** "13:05:00" becomes "1:05". */
export const clock = (time: string) => `${Number(time.slice(0, 2)) % 12 || 12}:${time.slice(3, 5)}`;

export const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

/** The average of the known values, to one decimal place, or null if there are none. */
export function average(values: (number | null)[]): number | null {
  const known = values.filter((value) => value !== null);
  if (known.length === 0) return null;
  return Math.round((known.reduce((sum, value) => sum + value, 0) / known.length) * 10) / 10;
}

/** Today as "2027-01-02", where the schools are. */
export const today = (now = new Date()) => new Intl.DateTimeFormat("en-CA", { dateStyle: "short", timeZone: "Asia/Kolkata" }).format(now);

/** 1 for Monday to 7 for Sunday, for a day like "2027-01-02". */
export const weekdayOf = (day: string) => new Date(`${day}T00:00:00Z`).getUTCDay() || 7;
