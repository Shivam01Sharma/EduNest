"use client";

import { useActionState, useEffect } from "react";
import { enterDemo } from "@/app/actions";
import { DOORS } from "@/lib/roles";
import { Arrow, BellLine, Child, Home } from "./icons";

const MARKS = { teacher: BellLine, parent: Child, admin: Home };

/** One light card for each login, with its mark and its colour. Works without JavaScript. */
export function DemoDoors({ small = false }: { small?: boolean }) {
  const [problem, enter, waiting] = useActionState(enterDemo, null);
  // These buttons are at the bottom of a long page. Start the next page at its top.
  useEffect(() => () => window.scrollTo({ top: 0, behavior: "instant" }), []);
  return (
    <form action={enter}>
      <ul className={small ? "grid gap-3 sm:grid-cols-3" : "grid gap-5 sm:grid-cols-[repeat(auto-fit,minmax(14rem,1fr))]"}>
        {DOORS.map(({ login, name, person, sees }) => {
          const Mark = MARKS[login];
          return (
            <li key={login} data-login={login}>
              <button
                name="role"
                value={login}
                disabled={waiting}
                className={`sheet group flex size-full flex-col text-left ${small ? "p-4" : "p-6 sm:min-h-64"} transition-[translate,box-shadow,border-color] duration-200 ease-page hover:-translate-y-1 hover:border-accent hover:shadow-[0_26px_44px_-24px_var(--accent)] active:translate-y-0 disabled:opacity-60`}
              >
                <span className={`grid place-items-center rounded-xl bg-accent-wash text-accent transition-colors duration-200 group-hover:bg-spine group-hover:text-on-panel ${small ? "size-10" : "size-12"}`}>
                  <Mark className={small ? "size-5" : "size-6"} />
                </span>
                <span className={`block font-serif font-medium ${small ? "mt-3 text-xl" : "mt-5 text-3xl"}`}>{name}</span>
                <span className="mt-1 block text-sm leading-6 text-soft">{person}</span>
                {!small && <span className="mt-3 block leading-7">{sees}</span>}
                <span className={`mt-auto flex items-center gap-2 font-medium text-accent ${small ? "pt-3" : "pt-6"}`}>
                  Enter
                  <Arrow className="size-5 transition-transform duration-200 group-hover:translate-x-1.5" />
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      <p role="status" className="mt-4 min-h-6">
        {waiting ? "Opening the demo school" : problem}
      </p>
    </form>
  );
}
