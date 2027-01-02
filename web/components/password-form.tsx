"use client";

import { useActionState } from "react";
import { signOut } from "@/app/actions";
import { choosePassword } from "@/app/school-actions";
import { Field, Problem } from "./form";

export function PasswordForm({ first }: { first: boolean }) {
  const [problem, save, waiting] = useActionState(choosePassword, null);
  return (
    <>
      <form action={save} noValidate className="sheet mt-6 space-y-5 p-5 sm:p-7">
        <Problem>{problem?.form}</Problem>
        <Field label={first ? "Starting password" : "Present password"} error={problem?.current}>
          {(own) => <input {...own} name="current" type="password" autoComplete="current-password" maxLength={200} />}
        </Field>
        <Field label="New password" hint="At least 10 characters. A short sentence is easy to remember." error={problem?.next}>
          {(own) => <input {...own} name="next" type="password" autoComplete="new-password" maxLength={200} />}
        </Field>
        <Field label="New password again" error={problem?.again}>
          {(own) => <input {...own} name="again" type="password" autoComplete="new-password" maxLength={200} />}
        </Field>
        <button disabled={waiting} className="button min-h-12 w-full justify-center disabled:opacity-60">
          {waiting ? "Saving" : "Save and go in"}
        </button>
      </form>
      {first && (
        <form action={signOut} className="mt-4">
          <button className="link min-h-11">Sign out</button>
        </form>
      )}
    </>
  );
}
