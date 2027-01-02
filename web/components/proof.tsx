import { Count } from "./charts";
import { shortDate } from "@/lib/dates";
import { type Cases, type Failure, type Origin, caseNumber, isAboutRisk } from "@/lib/results";

/** When, from which code and by which command a number was written. */
export function Receipt({ file, source }: { file: string; source: Origin }) {
  return (
    <dl className="mt-6 flex flex-wrap gap-x-6 gap-y-1 border-y border-rule py-3 font-mono text-xs leading-5">
      {[
        ["Written", shortDate(source.date)],
        ["Commit", source.commit.slice(0, 7) + (source.uncommitted_code ? ", with uncommitted changes" : "")],
        ["File", `results/${file}.json`],
        ["Command", source.command],
      ].map(([name, value]) => (
        <div key={name} className="flex min-w-0 gap-2">
          <dt className="text-soft">{name}</dt>
          <dd className="min-w-0 break-words">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function NotMeasured({ what }: { what: string }) {
  return (
    <p className="sheet px-5 py-4 leading-7">
      <strong className="font-medium">Not measured yet.</strong> <span className="text-soft">{what}</span>
    </p>
  );
}

/** Numbers of equal weight, on one ruled line each. */
export function Figures({ rows }: { rows: [name: string, value: string, note?: string][] }) {
  return (
    <dl className="border-t border-ink">
      {rows.map(([name, value, note]) => (
        <div
          key={name}
          className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-6 border-b border-rule py-3 sm:grid-cols-[15rem_9rem_minmax(0,1fr)]"
        >
          <dt className="font-medium">{name}</dt>
          <dd className="text-right font-mono sm:text-left">{value}</dd>
          {note && <dd className="col-span-2 text-soft sm:col-span-1">{note}</dd>}
        </div>
      ))}
    </dl>
  );
}

export function Limits({ children }: { children: React.ReactNode }) {
  return (
    <div className="mt-8 max-w-3xl rounded-md border border-marigold bg-wash px-5 py-4">
      <h3 className="text-xl">What this does not show</h3>
      <ul className="mt-2 list-disc space-y-1.5 pl-5 leading-7 marker:text-ink">{children}</ul>
    </div>
  );
}

/** The register of the test: one square for each case, in order. A cross is a failed case. */
export function CaseRegister({ test }: { test: Cases }) {
  const failed = new Set(test.failures.map(({ id }) => caseNumber(id)));
  return (
    <div
      role="img"
      aria-label={`${test.task_success.right} of ${test.task_success.of} cases right. Failed: ${test.failures.map(({ id }) => id).join(", ")}.`}
      className="grid w-full max-w-lg grid-cols-10 self-start overflow-hidden rounded-md border-t border-l border-edge/50 bg-sheet"
    >
      {Array.from({ length: test.cases }, (_, at) => at + 1).map((number) => {
        const wrong = failed.has(number);
        return (
          <span
            key={number}
            className={`grid aspect-square place-items-center animate-settle border-r border-b border-edge/50 font-mono text-xs ${wrong ? "bg-brick font-medium text-on-brick" : "bg-leaf-wash text-ink"}`}
            style={{ animationDelay: `${number * 8}ms` }}
          >
            {wrong ? (
              <>
                <span aria-hidden="true">✕</span>
                <span>{number}</span>
              </>
            ) : (
              number
            )}
          </span>
        );
      })}
    </div>
  );
}

const REASONS: Record<string, string> = {
  facts: "a fact is missing or wrong",
  sources: "the right source is missing",
  yes_or_no: "the facts are there, but the yes or no is wrong",
  routes: "wrong route",
};

/** A failed case is a sheet of its own, with its number stamped in red. */
export const FAILED = "sheet border-t-4 border-t-brick p-5 sm:p-6";
export const FailedMark = ({ id }: { id: string }) => (
  <span className="stamp mb-4 inline-block -rotate-2 px-2.5 py-1 text-sm font-medium text-brick">Wrong · {id}</span>
);

/** The numbers that matter most, large, as on the first page of a notebook. */
export function FrontPage({ figures }: { figures: { value: number; end?: string; name: string; note: string }[] }) {
  return (
    <dl className="squared grid gap-x-8 gap-y-10 rounded-lg border border-edge/60 p-6 sm:grid-cols-2 sm:p-10 xl:grid-cols-4">
      {figures.map(({ value, end, name, note }) => (
        <div key={name} className="flex flex-col-reverse justify-end bg-sheet/85">
          <dd className="mt-1 text-sm leading-6 text-soft">{note}</dd>
          <dt className="mt-3 font-medium">{name}</dt>
          <dd className="font-serif text-6xl font-medium tracking-tight sm:text-7xl">
            <Count value={value} />{end && <span className="text-2xl text-soft"> {end}</span>}
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function Failures({ failures }: { failures: Failure[] }) {
  return (
    <ol className="grid gap-5 xl:grid-cols-2">
      {failures.map((one) => (
        <li key={one.id} className={FAILED}>
          <FailedMark id={one.id} />
          <div className="min-w-0">
            {isAboutRisk(one) ? (
              <p className="leading-7">
                A question about risk. It and its answer are not quoted here, because they name a student
                and a score, and this page is public. They are in the result file.
              </p>
            ) : (
              <>
                <p className="font-serif text-xl leading-7">{one.messages.join(" / ")}</p>
                <dl className="mt-3 space-y-2 leading-7">
                  <div>
                    <dt className="text-sm text-soft">It answered</dt>
                    <dd className="break-words">{one.answer}</dd>
                  </div>
                  {one.failed_checks.includes("facts") && (
                    <div>
                      <dt className="text-sm text-soft">The answer had to contain</dt>
                      <dd>{one.expected.join(", ")}</dd>
                    </div>
                  )}
                </dl>
              </>
            )}
            <p className="mt-3 text-sm text-soft">
              Marked wrong: {one.failed_checks.map((check) => REASONS[check] ?? check).join("; ")}
            </p>
          </div>
        </li>
      ))}
    </ol>
  );
}
