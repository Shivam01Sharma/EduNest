"use client";

import { useState } from "react";
import { LOGINS } from "@/lib/roles";
import type { IdSlip as Slip } from "@/lib/types";
import { Check, Copy, Print } from "./icons";
import { Symbol } from "./wordmark";

const words = (school: string, { full_name, login_name, starting_password }: Slip) =>
  [school, full_name, `Login name: ${login_name}`, ...(starting_password ? [`Starting password: ${starting_password}`] : [])].join("\n");

export function CopyButton({ text, name = "Copy" }: { text: string; name?: string }) {
  const [state, setState] = useState<"ready" | "done" | "refused">("ready");
  return (
    <button
      type="button"
      className="button-quiet"
      onClick={() => navigator.clipboard.writeText(text).then(() => setState("done"), () => setState("refused"))}
    >
      {state === "done" ? <Check className="tick size-4 text-leaf" /> : <Copy className="size-4" />}
      <span role="status">{state === "ready" ? name : state === "done" ? "Copied" : "Please copy it by hand"}</span>
    </button>
  );
}

/** The slip that an admin hands over. The starting password exists only here, and only now. */
export function IdSlip({ school, slip, buttons = true }: { school: string; slip: Slip; buttons?: boolean }) {
  return (
    <article aria-label={`ID of ${slip.full_name}`} className="id-slip relative overflow-hidden rounded-lg border border-edge bg-sheet">
      <div className="flex items-center gap-3 border-b-2 border-dashed border-edge bg-accent-wash px-5 py-3">
        <Symbol className="size-9" />
        <p className="min-w-0 font-medium">{school}</p>
        <span className="stamp ml-auto shrink-0 px-2 py-0.5 text-xs text-accent">{LOGINS[slip.kind]}</span>
      </div>
      <div className="px-5 py-5">
        <h3 className="text-2xl break-words">{slip.full_name}</h3>
        <dl className="mt-4 grid gap-4 sm:grid-cols-2">
          <div>
            <dt className="text-sm text-soft">Login name</dt>
            <dd className="font-mono text-xl font-medium">{slip.login_name}</dd>
          </div>
          <div>
            <dt className="text-sm text-soft">Starting password</dt>
            {slip.starting_password ? (
              <dd className="font-mono text-xl font-medium">{slip.starting_password}</dd>
            ) : (
              <dd className="leading-6">None yet. Student login opens later, with this login name.</dd>
            )}
          </div>
        </dl>
        {slip.starting_password && (
          <p className="mt-4 border-t border-rule pt-3 text-sm leading-6">
            <strong className="font-medium">Shown only once.</strong> Hand it over now. It must be changed at the first login.
          </p>
        )}
        {buttons && (
          <div className="mt-4 flex flex-wrap gap-3">
            <CopyButton text={words(school, slip)} />
            <PrintButton />
          </div>
        )}
      </div>
    </article>
  );
}

export function PrintButton({ name = "Print" }: { name?: string }) {
  return (
    <button type="button" className="button-quiet" onClick={() => window.print()}>
      <Print className="size-4" />
      {name}
    </button>
  );
}
