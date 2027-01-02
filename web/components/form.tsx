"use client";

import { useId } from "react";
import { Check, Halt, Search } from "./icons";

type Own = { id: string; className: string; "aria-invalid"?: true; "aria-describedby"?: string };

/** One field of a form: its name, the control, and under it what is wrong or what helps. */
export function Field({ label, error, hint, className = "", children }: {
  label: string;
  error?: string | null;
  hint?: string;
  className?: string;
  children: (own: Own) => React.ReactNode;
}) {
  const id = useId();
  const note = error ?? hint;
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">{label}</label>
      {children({ id, className: "field", ...(error && { "aria-invalid": true }), ...(note && { "aria-describedby": `${id}-note` }) })}
      {note && (
        <p id={`${id}-note`} className={`mt-1.5 flex gap-1.5 text-sm leading-5 ${error ? "font-medium text-brick" : "text-soft"}`}>
          {error && <Halt className="mt-0.5 size-4" />}
          {note}
        </p>
      )}
    </div>
  );
}

/** Finds while the reader types. */
export function SearchField({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return (
    <Field label={label} className="min-w-0 grow basis-64 sm:max-w-sm">
      {(own) => (
        <span className="relative block">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-5 -translate-y-1/2 text-soft" />
          <input {...own} type="search" value={value} maxLength={80} onChange={(event) => onChange(event.target.value)} className="field pl-10" />
        </span>
      )}
    </Field>
  );
}

export function Choice({ label, value, options, onChange }: {
  label: string;
  value: string;
  options: { value: string; name: string }[];
  onChange: (value: string) => void;
}) {
  return (
    <Field label={label} className="min-w-36">
      {(own) => (
        <select {...own} value={value} onChange={(event) => onChange(event.target.value)}>
          {options.map((one) => <option key={one.value} value={one.value}>{one.name}</option>)}
        </select>
      )}
    </Field>
  );
}

/** Says shortly that something was done. Give each message its own `key`, so that it starts again. */
export function Toast({ children }: { children: string | null }) {
  return (
    <div role="status" className="pointer-events-none fixed inset-x-4 bottom-5 z-40 flex justify-center">
      {children && (
        <p key={children} className="toast flex max-w-lg items-center gap-3 rounded-md bg-navy px-4 py-3 text-white shadow-2xl ring-1 ring-white/25">
          <Check className="tick size-5 text-marigold" />
          {children}
        </p>
      )}
    </div>
  );
}

/** What went wrong with the whole form, in words. */
export function Problem({ children }: { children?: React.ReactNode }) {
  if (!children) return null;
  return <p role="alert" className="flex gap-2 rounded-md border border-brick bg-brick-wash px-4 py-3 font-medium"><Halt className="mt-1 size-4" />{children}</p>;
}
