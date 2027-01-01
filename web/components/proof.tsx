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
    <p className="border-l-4 border-edge bg-sheet px-4 py-3 leading-7">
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
    <div className="mt-8 max-w-3xl border-l-4 border-marigold pl-5">
      <h3 className="text-xl">What this does not show</h3>
      <ul className="mt-2 list-disc space-y-1.5 pl-5 leading-7 marker:text-edge">{children}</ul>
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
      className="grid w-full max-w-md grid-cols-10 self-start border-t border-l border-rule bg-sheet"
    >
      {Array.from({ length: test.cases }, (_, at) => at + 1).map((number) => {
        const wrong = failed.has(number);
        return (
          <span
            key={number}
            className={`grid aspect-square place-items-center border-r border-b border-rule font-mono text-xs ${wrong ? "bg-brick font-medium text-on-brick" : "text-soft"}`}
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

export function Failures({ failures }: { failures: Failure[] }) {
  return (
    <ol className="border-t border-ink">
      {failures.map((one) => (
        <li key={one.id} className="grid gap-x-6 gap-y-3 border-b border-rule py-5 sm:grid-cols-[3rem_minmax(0,1fr)]">
          <span className="font-mono text-sm text-brick">{one.id}</span>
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
