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
