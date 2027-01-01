"use client";

import { useActionState, useEffect } from "react";
import { enterDemo } from "@/app/actions";
import type { Role } from "@/lib/types";
import { Arrow } from "./icons";

const DOORS: { role: Role; name: string; sees: string }[] = [
  { role: "teacher", name: "Teacher", sees: "Early Bell for classes 9‑A and 9‑B, and Ask" },
  { role: "parent", name: "Parent", sees: "Two children, in 9‑A and 10‑B" },
  { role: "admin", name: "School admin", sees: "People, classes, notices and Early Bell for the whole school" },
];

/** Three lines in the visitors' book. Works without JavaScript too. */
export function DemoDoors() {
  const [problem, enter, waiting] = useActionState(enterDemo, null);
  // These buttons are at the bottom of a long page. Start the next page at its top.
  useEffect(() => () => window.scrollTo(0, 0), []);
  return (
    <form action={enter}>
      <ul className="border-t border-ink">
        {DOORS.map(({ role, name, sees }) => (
          <li key={role} className="border-b border-rule">
            <button
              name="role"
              value={role}
              disabled={waiting}
              className="group grid w-full grid-cols-[1fr_auto] items-center gap-x-4 px-1 py-5 text-left transition-colors hover:bg-wash disabled:opacity-60 sm:grid-cols-[13rem_1fr_auto] sm:px-3"
            >
              <span className="font-serif text-2xl font-medium">{name}</span>
              <span className="col-start-1 mt-1 text-soft group-hover:text-ink sm:col-start-2 sm:mt-0">{sees}</span>
              <span className="col-start-2 row-span-2 row-start-1 flex items-center gap-2 font-medium sm:col-start-3 sm:row-span-1">
                <span className="sr-only sm:not-sr-only">Enter</span>
                <Arrow className="size-5 transition-transform group-hover:translate-x-1" />
              </span>
            </button>
          </li>
        ))}
      </ul>
      <p role="status" className="mt-4 min-h-6">
        {waiting ? "Opening the demo school" : problem}
      </p>
    </form>
  );
}
