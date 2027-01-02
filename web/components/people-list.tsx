"use client";

import Link from "next/link";
import { useState } from "react";
import { Empty } from "./empty";
import { Choice, SearchField } from "./form";
import { Next } from "./icons";
import { Register } from "./page";
import { Panel } from "./side-panel";

export type Entry = {
  key: string;
  name: string;
  roll?: number;
  /** The classes this person belongs to, teaches in, or has children in. */
  places: string[];
  cells: string[];
  facts: { name: string; lines: string[] }[];
  ask?: string;
};

const PART = 40;

/** One kind of people: search, a class filter, and a side panel for each person. */
export function PeopleList({ caption, head, numbers, people, classes }: {
  caption: string;
  head: string[];
  numbers?: string;
  people: Entry[];
  classes: string[];
}) {
  const [find, setFind] = useState("");
  const [place, setPlace] = useState("");
  const [most, setMost] = useState(PART);
  const [open, setOpen] = useState<Entry | null>(null);
  const wanted = find.trim().toLowerCase();
  const found = people.filter(
    (one) => (!place || one.places.includes(place)) && [one.name, ...one.cells].join(" ").toLowerCase().includes(wanted),
  );
  return (
    <>
      <div className="mb-5 flex flex-wrap items-end gap-4">
        <SearchField label="Find by name or any other word" value={find} onChange={(value) => { setFind(value); setMost(PART); }} />
        <Choice
          label="Class"
          value={place}
          onChange={(value) => { setPlace(value); setMost(PART); }}
          options={[{ value: "", name: "All classes" }, ...classes.map((name) => ({ value: name, name }))]}
        />
        <p role="status" className="ml-auto pb-2.5 font-mono text-sm text-soft">{found.length} of {people.length}</p>
      </div>
      {found.length === 0 ? (
        <Empty art="register" title={people.length ? "Nobody here matches" : "Nobody has been entered yet"}>
          {people.length ? "Try fewer letters, or choose all classes." : "The school’s register is still empty."}
        </Empty>
      ) : (
        <div className="sheet px-4 sm:px-6">
          <Register
            caption={caption}
            head={head}
            numbers={numbers}
            empty=""
            lines={found.slice(0, most).map((one) => ({
              key: one.key,
              number: one.roll,
              cells: [
                {
                  text: one.name,
                  node: (
                    <button type="button" onClick={() => setOpen(one)} className="group -my-2.5 inline-flex min-h-11 items-center gap-1.5 text-left font-medium text-link hover:underline">
                      {one.name}
                      <Next className="size-3.5 transition-transform group-hover:translate-x-0.5" />
                    </button>
                  ),
                },
                ...one.cells.map((text, at) => ({ text, mono: /email|number/i.test(head[at + 1] ?? ""), look: "break-words" })),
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
      {open && (
        <Panel name={open.name} onClose={() => setOpen(null)}>
          <div className="flex items-center gap-4 pr-12">
            <span aria-hidden="true" className="grid size-16 shrink-0 place-items-center rounded-full bg-spine font-serif text-2xl text-on-panel">
              {open.name.split(" ").map((word) => word[0]).slice(0, 2).join("")}
            </span>
            <h2 className="text-3xl">{open.name}</h2>
          </div>
          <dl className="mt-7 border-t border-rule">
            {open.facts.map(({ name, lines }) => (
              <div key={name} className="grid gap-x-6 gap-y-1 border-b border-rule py-4 sm:grid-cols-[9rem_minmax(0,1fr)]">
                <dt className="text-soft">{name}</dt>
                <dd className="space-y-1 font-medium break-words">{lines.map((line) => <p key={line}>{line}</p>)}</dd>
              </div>
            ))}
          </dl>
          <div className="mt-6 flex flex-wrap gap-3">
            {open.ask && <Link href={`/ask?q=${encodeURIComponent(open.ask)}`} className="button">Ask about attendance</Link>}
            {open.places.slice(0, 4).map((name) => (
              <Link key={name} href={`/classes?class=${name}`} className="button-quiet">Open class {name}</Link>
            ))}
          </div>
        </Panel>
      )}
    </>
  );
}
