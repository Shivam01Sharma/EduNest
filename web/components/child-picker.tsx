"use client";

import { useState } from "react";
import { SearchField } from "./form";
import { Close } from "./icons";

export type Pupil = { id: number; name: string; place: string };

/** Finds students by name and keeps the chosen ones on top. */
export function ChildPicker({ students, chosen, onChange }: { students: Pupil[]; chosen: number[]; onChange: (ids: number[]) => void }) {
  const [find, setFind] = useState("");
  const wanted = find.trim().toLowerCase();
  const found = wanted ? students.filter((one) => !chosen.includes(one.id) && `${one.name} ${one.place}`.toLowerCase().includes(wanted)) : [];
  const own = chosen.flatMap((id) => students.find((one) => one.id === id) ?? []);
  return (
    <div>
      <SearchField label="Find a child by name or class" value={find} onChange={setFind} />
      {wanted && (
        <ul aria-label="Students found" className="mt-2 max-h-52 overflow-y-auto rounded-md border border-rule">
          {found.slice(0, 12).map((one) => (
            <li key={one.id} className="border-b border-rule last:border-0">
              <button type="button" onClick={() => { onChange([...chosen, one.id]); setFind(""); }} className="flex min-h-11 w-full items-center justify-between gap-3 px-3 text-left hover:bg-accent-wash">
                {one.name}
                <span className="font-mono text-sm text-soft">{one.place}</span>
              </button>
            </li>
          ))}
          {found.length === 0 && <li className="px-3 py-3 text-soft">No student with this name</li>}
          {found.length > 12 && <li className="px-3 py-3 text-sm text-soft">{found.length - 12} more. Write more letters.</li>}
        </ul>
      )}
      <ul aria-label="Chosen children" className="mt-3 flex flex-wrap gap-2">
        {own.map((one) => (
          <li key={one.id} className="flex animate-settle items-center gap-1 rounded-full bg-accent-wash pl-3.5">
            {one.name} <span className="font-mono text-sm text-soft">{one.place}</span>
            <button type="button" aria-label={`Take away ${one.name}`} onClick={() => onChange(chosen.filter((id) => id !== one.id))} className="grid size-11 place-items-center rounded-full hover:bg-rule">
              <Close className="size-4" />
            </button>
          </li>
        ))}
        {own.length === 0 && <li className="text-soft">No child chosen yet</li>}
      </ul>
    </div>
  );
}
