"use client";

import { useEffect, useRef, useState } from "react";
import type { Level, PersonKind } from "@/lib/types";
import type { Pupil } from "./child-picker";
import { Empty } from "./empty";
import { Choice, SearchField, Toast } from "./form";
import { Next } from "./icons";
import { Register } from "./page";
import { PersonPanel } from "./person-panel";

export type Entry = {
  kind: PersonKind;
  id: number;
  name: string;
  roll?: number;
  /** The classes this person belongs to, teaches in, or has children in. */
  places: string[];
  status: string;
  level?: string;
  cells: string[];
  facts: { name: string; lines: string[] }[];
  ask?: string;
  edit: { email?: string; level?: Level | null; class_id?: number; roll_no?: number; admission_no?: string; children?: number[] };
  /** A one-click demo account, whose login stays as it is. */
  fixed?: boolean;
};

const PART = 40;
const LEVEL_NAMES = { admin: "School admin", principal: "Principal", vice_principal: "Vice principal", head: "Head of department", class: "Class teacher", teacher: "Subject teacher" };

/** What is new or different since the last look, so that the eye finds it. */
function useNews(people: Entry[]): Map<number, string> {
  const before = useRef(new Map(people.map((one) => [one.id, JSON.stringify(one)])));
  const [news, setNews] = useState(new Map<number, string>());
  useEffect(() => {
    const now = new Map(people.map((one) => [one.id, JSON.stringify(one)]));
    const found = new Map<number, string>();
    for (const [id, words] of now) {
      const old = before.current.get(id);
      if (old !== words) found.set(id, old === undefined ? "row-new" : "row-lit");
    }
    before.current = now;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- compares with the page before
    if (found.size) setNews(found);
  }, [people]);
  return news;
}

/** One kind of people: search, filters, and a side panel with the details and actions of a person. */
export function PeopleList({ school, caption, head, numbers, people, classes, students, levels }: {
  school: string;
  caption: string;
  head: string[];
  numbers?: string;
  people: Entry[];
  classes: { id: number; name: string }[];
  students: Pupil[];
  levels: boolean;
}) {
  const [find, setFind] = useState("");
  const [place, setPlace] = useState("");
  const [level, setLevel] = useState("");
  const [status, setStatus] = useState("");
  const [most, setMost] = useState(PART);
  const [open, setOpen] = useState<number | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const news = useNews(people);
  const wanted = find.trim().toLowerCase();
  const found = people
    .filter(
      (one) =>
        (!place || one.places.includes(place)) &&
        (!level || one.level === level) &&
        (!status || one.status === status) &&
        [one.name, ...one.cells].join(" ").toLowerCase().includes(wanted),
    )
    // Somebody who was just added stands on top, where the admin looks.
    .sort((a, b) => Number(news.get(b.id) === "row-new") - Number(news.get(a.id) === "row-new"));
  const person = people.find((one) => one.id === open);
  const pick = (use: (value: string) => void) => (value: string) => { use(value); setMost(PART); };
  return (
    <>
      <div className="mb-5 flex flex-wrap items-end gap-4">
        <SearchField label="Find by name or any other word" value={find} onChange={pick(setFind)} />
        <Choice label="Class" value={place} onChange={pick(setPlace)} options={[{ value: "", name: "All classes" }, ...classes.map(({ name }) => ({ value: name, name }))]} />
        {levels && <Choice label="Level" value={level} onChange={pick(setLevel)} options={[{ value: "", name: "All levels" }, ...Object.entries(LEVEL_NAMES).map(([value, name]) => ({ value, name }))]} />}
        <Choice label="Status" value={status} onChange={pick(setStatus)} options={["", "Active", ...(numbers ? [] : ["Starting password"]), "Switched off"].map((value) => ({ value, name: value || "Any status" }))} />
        <p role="status" className="ml-auto pb-2.5 font-mono text-sm text-soft">{found.length} of {people.length}</p>
      </div>
      {found.length === 0 ? (
        <Empty art="register" title={people.length ? "Nobody here matches" : "Nobody has been entered yet"}>
          {people.length ? "Try fewer letters, or choose all classes." : "Press “Add a person”, or add many at once from a file."}
        </Empty>
      ) : (
        <div className="sheet px-4 sm:px-6">
          <Register
            caption={caption}
            head={head}
            numbers={numbers}
            empty=""
            lines={found.slice(0, most).map((one) => ({
              key: one.id,
              number: one.roll,
              look: `${news.get(one.id) ?? ""} ${one.status === "Switched off" ? "text-soft" : ""}`,
              cells: [
                {
                  text: one.name,
                  node: (
                    <button type="button" data-person={one.id} onClick={() => setOpen(one.id)} className="group -my-2.5 inline-flex min-h-11 items-center gap-1.5 text-left font-medium text-link hover:underline">
                      {one.name}
                      <Next className="size-3.5 transition-transform group-hover:translate-x-0.5" />
                    </button>
                  ),
                },
                ...one.cells.map((text, at) => ({ text, mono: /login|number/i.test(head[at + 1] ?? ""), look: /^login/i.test(head[at + 1] ?? "") ? "whitespace-nowrap" : "break-words" })),
              ],
            }))}
          />
        </div>
      )}
      {found.length > most && (
        <button type="button" onClick={() => setMost(most + PART)} className="button-quiet mt-5">
          Show {Math.min(PART, found.length - most)} more
        </button>
      )}
      {person && (
        <PersonPanel key={person.id} school={school} person={person} classes={classes} students={students} onDone={setDone} onClose={() => setOpen(null)} />
      )}
      <Toast>{done}</Toast>
    </>
  );
}
