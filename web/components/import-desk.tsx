"use client";

import { useState, useTransition } from "react";
import { importPeople } from "@/app/school-actions";
import { counted } from "@/lib/school";
import type { ImportResult } from "@/lib/types";
import { Choice, Problem } from "./form";
import { Check, Halt, Paper } from "./icons";
import { CopyButton, IdSlip, PrintButton } from "./id-slip";

type Kind = "student" | "teacher" | "parent";
const MAX_BYTES = 150_000;
const KINDS = [{ value: "student", name: "Students" }, { value: "teacher", name: "Teachers" }, { value: "parent", name: "Parents" }];

/** The first line of a file and what each column may hold. */
const COLUMNS: Record<Kind, { name: string; help: string }[]> = {
  student: [
    { name: "name", help: "needed" },
    { name: "class", help: "needed, like 9-A" },
    { name: "roll number", help: "empty: the next free one" },
    { name: "admission number", help: "empty: made from the login name" },
  ],
  teacher: [{ name: "name", help: "needed" }, { name: "email", help: "may be empty" }, { name: "level", help: "empty, vice principal or principal" }],
  parent: [{ name: "name", help: "needed" }, { name: "email", help: "may be empty" }, { name: "children", help: "admission numbers with ; between them" }],
};

function example(kind: Kind, place: string): string {
  const line = { student: `Asha Example,${place},,`, teacher: "Asha Example,,", parent: "Asha Example,," }[kind];
  return `${COLUMNS[kind].map((one) => one.name).join(",")}\n${line}\n`;
}

/** Drop a file, read the preview, and save only when every line is right. */
export function ImportDesk({ school, first, classes }: { school: string; first: Kind; classes: string[] }) {
  const [kind, setKind] = useState<Kind>(first);
  const [file, setFile] = useState<{ name: string; text: string } | null>(null);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [over, setOver] = useState(false);
  const [working, start] = useTransition();

  function read(kindNow: Kind, name: string, text: string, save = false) {
    setProblem(null);
    start(async () => {
      const done = await importPeople(kindNow, text, save);
      if (done.problem !== undefined) return setProblem(done.problem);
      setFile({ name, text });
      setResult(done.data);
    });
  }

  async function take(given: File | undefined) {
    if (!given) return;
    setResult(null);
    if (!/\.csv$/i.test(given.name)) return setProblem("Choose a .csv file. In Excel: Save as, CSV UTF-8.");
    if (given.size > MAX_BYTES) return setProblem("The file is larger than 150 KB. Split it into smaller files.");
    read(kind, given.name, await given.text());
  }

  if (result?.saved) {
    const withPassword = result.slips.some((one) => one.starting_password);
    const list = result.slips.map((one) => [one.full_name, one.login_name, one.starting_password].filter(Boolean).join("\t")).join("\n");
    return (
      <section aria-labelledby="done">
        <h2 id="done" className="flex items-center gap-3 text-3xl"><Check className="tick size-8 text-leaf" />{counted(result.slips.length, "person", "people")} added</h2>
        <p role="status" className="mt-2 max-w-2xl leading-7">
          {withPassword ? "The starting passwords are shown only once. Print or copy them before you leave this page." : "Their login names are kept for the student login, which opens later."}
        </p>
        <div className="mt-4 flex flex-wrap gap-3">
          <PrintButton name="Print all" />
          <CopyButton text={list} name="Copy all" />
          <button type="button" className="button-quiet" onClick={() => { setResult(null); setFile(null); }}>Add another file</button>
        </div>
        <ul className="mt-6 grid gap-4 lg:grid-cols-2">
          {result.slips.map((slip) => <li key={slip.id}><IdSlip school={school} slip={slip} buttons={false} /></li>)}
        </ul>
      </section>
    );
  }

  const wrong = result?.rows.filter((row) => row.error).length ?? 0;
  const good = (result?.rows.length ?? 0) - wrong;
  return (
    <div className="space-y-8">
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
        <div>
          <Choice
            label="Who is in the file"
            value={kind}
            options={KINDS}
            onChange={(value) => { setKind(value as Kind); if (file) read(value as Kind, file.name, file.text); }}
          />
          <label
            onDragOver={(event) => { event.preventDefault(); setOver(true); }}
            onDragLeave={() => setOver(false)}
            onDrop={(event) => { event.preventDefault(); setOver(false); void take(event.dataTransfer.files[0]); }}
            className={`squared mt-5 flex min-h-52 cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed px-5 py-8 text-center transition-colors has-focus-visible:outline-3 has-focus-visible:outline-marigold ${over ? "border-leaf" : "border-edge hover:border-accent"}`}
          >
            <span className="grid size-12 place-items-center rounded-full bg-accent-wash text-accent"><Paper className="size-6" /></span>
            <span className="font-serif text-2xl">{over ? "Let it go here" : file ? file.name : "Drop the CSV file here"}</span>
            <span className="text-soft">{file ? "Drop or choose another file to replace it" : "or press to choose it"}</span>
            <input type="file" accept=".csv" aria-label="CSV file" className="sr-only" onChange={(event) => { void take(event.target.files?.[0]); event.target.value = ""; }} />
          </label>
        </div>
        <section aria-labelledby="shape" className="sheet self-start p-5">
          <h2 id="shape" className="text-2xl">What the file needs</h2>
          <p className="mt-1 leading-7 text-soft">The first line names the columns. Up to 200 people in one file.</p>
          <dl className="mt-3 border-t border-rule">
            {COLUMNS[kind].map(({ name, help }) => (
              <div key={name} className="flex flex-wrap justify-between gap-x-4 border-b border-rule py-2.5"><dt className="font-mono text-sm leading-6">{name}</dt><dd className="text-sm leading-6 text-soft">{help}</dd></div>
            ))}
          </dl>
          <a download={`${kind}s-example.csv`} href={`data:text/csv;charset=utf-8,${encodeURIComponent(example(kind, classes[0] ?? "9-A"))}`} className="link mt-3 inline-flex min-h-11 items-center">Get an example file</a>
        </section>
      </div>
      <Problem>{problem ?? result?.problem}</Problem>
      {working && !result && <p role="status">Reading every line</p>}
      {result && result.rows.length > 0 && (
        <section aria-labelledby="preview">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 id="preview" className="text-3xl">Nothing is saved yet</h2>
              <p role="status" className="mt-1">{wrong ? `${counted(good, "good line")}, ${counted(wrong, "line")} with an error. Correct the file and drop it again.` : `All ${counted(good, "line")} good.`.replace("1 line good", "1 line is good").replace("lines good", "lines are good")}</p>
            </div>
            <button type="button" disabled={working || wrong > 0} onClick={() => file && read(kind, file.name, file.text, true)} className="button min-h-12 disabled:cursor-not-allowed disabled:opacity-50">
              {working ? "Saving" : `Add ${counted(result.rows.length, "person", "people")}`}
            </button>
          </div>
          <div role="region" aria-label="Lines of the file" tabIndex={0} className="sheet mt-4 max-h-[32rem] overflow-auto">
            <table className="w-full min-w-[44rem] text-left">
              <thead className="sticky top-0 bg-sheet">
                <tr className="border-b border-ink text-sm text-soft">
                  <th scope="col" className="w-16 border-r-2 border-margin py-3 pr-3 text-right font-normal">Line</th>
                  <th scope="col" className="py-3 pl-4 font-medium">Check</th>
                  {result.columns.map((name) => <th key={name} scope="col" className="py-3 pr-4 font-medium">{name}</th>)}
                </tr>
              </thead>
              <tbody>
                {result.rows.map(({ line, cells, error }) => (
                  <tr key={line} className={`border-b border-rule align-top ${error ? "bg-brick-wash" : ""}`}>
                    <td className="border-r-2 border-margin py-3 pr-3 text-right font-mono text-sm text-soft">{line}</td>
                    <td className="max-w-72 py-3 pr-5 pl-4">
                      <span className={`flex gap-1.5 font-medium ${error ? "text-brick" : "text-leaf"}`}>
                        {error ? <Halt className="mt-1 size-4" /> : <Check className="mt-1 size-4" />}
                        {error ?? "Good"}
                      </span>
                    </td>
                    {cells.map((cell, at) => <td key={at} className="py-3 pr-4 break-words">{cell || <span className="text-soft">empty</span>}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
