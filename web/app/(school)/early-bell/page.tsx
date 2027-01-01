import type { Metadata } from "next";
import Link from "next/link";
import { Bell as BellMark, Flag } from "@/components/icons";
import { TrendBars } from "@/components/trend-bars";
import { longDate } from "@/lib/dates";
import { get, only } from "@/lib/server";
import type { Bell, BellStudent } from "@/lib/types";

export const metadata: Metadata = { title: "Early Bell" };

function Line({ student }: { student: BellStudent }) {
  const question = `What is ${student.full_name}'s attendance in ${student.class_name}?`;
  return (
    <li className="grid grid-cols-[2.75rem_1fr] border-b border-rule sm:grid-cols-[4.5rem_1fr]">
      <p className="border-r-2 border-margin pt-7 pr-2 text-right font-mono text-sm text-soft sm:pr-4">
        <span className="sr-only">Roll number </span>
        {student.roll_no}
      </p>
      <div className="grid min-w-0 gap-x-10 gap-y-5 py-6 pl-4 sm:pl-8 xl:grid-cols-[minmax(0,1.5fr)_auto_auto]">
        <div>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <h2 className="text-2xl">{student.full_name}</h2>
            <span className="font-mono text-sm text-soft">{student.class_name}</span>
            <span className="inline-flex items-center gap-1.5 border border-brick px-2 py-0.5 font-mono text-xs text-brick">
              <Flag className="size-3.5" />
              Flagged {student.score.toFixed(2)}
            </span>
          </div>
          <ul className="mt-3 space-y-1.5 leading-7">
            {student.reasons.map((reason) => (
              <li key={reason} className="flex gap-3">
                <span aria-hidden="true" className="mt-3.5 h-px w-3 shrink-0 bg-brick" />
                {reason}
              </li>
            ))}
            {student.reasons.length === 0 && <li className="text-soft">No single reason stands out.</li>}
            {student.absent_last_day && (
              <li className="font-medium underline decoration-marigold decoration-2 underline-offset-4">
                Absent on the last marked day
              </li>
            )}
          </ul>
          <Link
            href={`/ask?q=${encodeURIComponent(question)}`}
            className="mt-2 inline-flex min-h-11 items-center text-sm font-medium underline decoration-edge underline-offset-4 hover:decoration-marigold hover:decoration-2"
          >
            Ask about {student.full_name.split(" ")[0]}
            <span className="sr-only"> {student.full_name.split(" ").slice(1).join(" ")}</span>
          </Link>
        </div>
        <div className="flex flex-wrap gap-x-10 gap-y-5 xl:contents">
          <div className="w-52">
            <TrendBars
              name="Attendance by week"
              trend={student.attendance}
              unit="Week of "
              compared="Last three school weeks against the three before"
            />
          </div>
          <div className="w-40">
            <TrendBars name="Average marks by exam" trend={student.marks} compared="Last exam against the one before" />
          </div>
        </div>
      </div>
    </li>
  );
}

export default async function EarlyBell({ searchParams }: PageProps<"/early-bell">) {
  await only("teacher", "admin");
  const [bell, { class: wanted }] = await Promise.all([get<Bell>("/early-bell"), searchParams]);
  const chosen = bell.classes.find((name) => name === wanted);
  const shown = bell.students.filter((student) => !chosen || student.class_name === chosen);
  const absent = shown.filter((student) => student.absent_last_day).length;
  return (
    <main id="main" className="min-w-0 px-5 py-8 sm:px-10 lg:py-12">
      <div className="max-w-6xl">
        <p className="font-mono text-sm text-soft">{longDate(new Date())}</p>
        <div className="mt-2 flex items-center gap-4">
          <h1 className="text-4xl sm:text-5xl">Early Bell</h1>
          <BellMark ring className="size-10 sm:size-12" />
        </div>
        <p className="mt-4 max-w-2xl text-lg leading-8">
          {shown.length === 0
            ? "Nobody is flagged today."
            : `${shown.length} ${shown.length === 1 ? "student" : "students"} to check on, strongest signals first.`}
          {bell.last_school_day && (
            <>
              {" "}
              The register was last marked on {longDate(bell.last_school_day)}
              {absent > 0 && `, when ${absent} of them ${absent === 1 ? "was" : "were"} absent`}.
            </>
          )}
        </p>
        <p className="mt-2 max-w-2xl text-soft">
          The score is a model’s estimate from demo data, not a verdict.
        </p>
        {bell.classes.length > 1 && (
          <nav aria-label="Class" className="mt-6 flex flex-wrap gap-x-1 border-b border-ink">
            {[undefined, ...bell.classes].map((name) => (
              <Link
                key={name ?? "all"}
                href={name ? `/early-bell?class=${name}` : "/early-bell"}
                aria-current={name === chosen ? "true" : undefined}
                className="flex min-h-11 items-center px-4 font-medium text-soft hover:text-ink aria-[current=true]:bg-ink aria-[current=true]:text-paper"
              >
                {name ?? "All classes"}
              </Link>
            ))}
          </nav>
        )}
        {shown.length > 0 ? (
          <ol>
            {shown.map((student) => (
              <Line key={student.student_id} student={student} />
            ))}
          </ol>
        ) : (
          <p className="border-b border-rule py-10 leading-7 text-soft">
            {bell.students_scored === 0
              ? "No student here has a learning record yet, so there is nothing to score."
              : "No student here is above the model’s limit. That is not a promise that everyone is fine."}
          </p>
        )}
        {bell.note && (
          <div className="mt-8 max-w-3xl space-y-2 text-sm leading-6 text-soft">
            <p>{bell.note}</p>
            <p>
              Reasons come from the risk model’s data: {bell.data_label} Trends come from the school’s own
              register and exams. Attendance compares the last three school weeks with the three before;
              marks compare the last two exams. Less than 5 points is called steady.
            </p>
            <p className="font-mono text-xs">Risk model {bell.model_version}</p>
          </div>
        )}
      </div>
    </main>
  );
}
