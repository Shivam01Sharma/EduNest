"use client";

import { useActionState, useEffect } from "react";
import { enterDemo } from "@/app/actions";
import type { Login } from "@/lib/roles";
import { Arrow } from "./icons";

export type Door = { login: Login; name: string; person: string; sees: string };

/** One register for each login, in its own colour, with a label on the cover. Works without JavaScript. */
export function DemoDoors({ doors }: { doors: Door[] }) {
  const [problem, enter, waiting] = useActionState(enterDemo, null);
  // These buttons are at the bottom of a long page. Start the next page at its top.
  useEffect(() => () => window.scrollTo({ top: 0, behavior: "instant" }), []);
  return (
    <form action={enter}>
      <ul className="grid gap-5 sm:grid-cols-[repeat(auto-fit,minmax(14rem,1fr))]">
        {doors.map(({ login, name, person, sees }) => (
          <li key={login} data-login={login}>
            <button
              name="role"
              value={login}
              disabled={waiting}
              className="group relative flex size-full flex-col rounded-r-lg rounded-l-sm bg-spine py-6 pr-5 pl-9 text-left text-on-panel shadow-[0_14px_28px_-18px_rgb(var(--shade)/0.8)] ring-1 ring-on-panel/20 transition-[translate,box-shadow] duration-200 ease-page hover:-translate-y-1 hover:shadow-[0_24px_36px_-18px_rgb(var(--shade)/0.9)] active:translate-y-0 disabled:opacity-60 sm:min-h-72"
            >
              <span aria-hidden="true" className="absolute inset-y-0 left-0 w-4 rounded-l-sm border-r border-on-panel/35 bg-navy/25" />
              <span className="block w-full rounded-sm bg-[#faf8f3] px-4 pt-3 pb-4 text-navy">
                <span className="ruled block font-serif text-2xl leading-9 font-medium [--line:2.25rem] [--rule:#ddd8ca]">{name}</span>
                <span className="mt-2 block font-mono text-xs leading-5">{person}</span>
              </span>
              <span className="mt-5 block leading-7">{sees}</span>
              <span className="mt-auto flex items-center gap-2 pt-6 font-medium">
                Enter
                <Arrow className="size-5 transition-transform duration-200 group-hover:translate-x-1.5" />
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
