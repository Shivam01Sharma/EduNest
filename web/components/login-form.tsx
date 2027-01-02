"use client";

import { useActionState, useEffect, useRef, useState } from "react";
import { logIn } from "@/app/actions";
import { Field } from "./form";
import { Arrow, Eye } from "./icons";

export function LoginForm() {
  const [problem, enter, waiting] = useActionState(logIn, null);
  const [shown, setShown] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  // After a mistake the cursor stands in the first field that needs help.
  useEffect(() => {
    if (!problem) return;
    form.current?.querySelector<HTMLInputElement>(problem.email ? "[name=email]" : "[name=password]")?.focus();
  }, [problem]);
  return (
    <form ref={form} action={enter} noValidate className="mt-7 space-y-5">
      {problem?.form && (
        <p role="alert" className="rounded-md border border-brick bg-brick-wash px-4 py-3 font-medium">{problem.form}</p>
      )}
      <Field label="Login name or email" error={problem?.email}>
        {(own) => <input {...own} name="email" type="text" autoCapitalize="none" spellCheck={false} autoComplete="username" maxLength={254} required defaultValue={problem?.given} />}
      </Field>
      <Field label="Password" error={problem?.password}>
        {(own) => (
          <span className="relative block">
            <input {...own} name="password" type={shown ? "text" : "password"} autoComplete="current-password" maxLength={200} required className="field pr-24" />
            <button
              type="button"
              aria-pressed={shown}
              onClick={() => setShown(!shown)}
              className="absolute inset-y-0 right-0 flex items-center gap-1.5 rounded-r-md px-3 text-sm font-medium text-link"
            >
              <Eye className="size-5" />
              {shown ? "Hide" : "Show"}
              <span className="sr-only"> password</span>
            </button>
          </span>
        )}
      </Field>
      <button disabled={waiting} className="button min-h-12 w-full justify-center text-base disabled:opacity-60">
        {waiting ? "Opening the gate" : "Log in"}
        {!waiting && <Arrow className="size-5" />}
      </button>
    </form>
  );
}
