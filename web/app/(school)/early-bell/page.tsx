import type { Metadata } from "next";
import Link from "next/link";
import { Columns, Count, LineChart, Progress, Ring, Status } from "@/components/charts";
import { Empty } from "@/components/empty";
import { Bell as BellMark, Next } from "@/components/icons";
import { Page, Tabs } from "@/components/page";
import { SidePanel } from "@/components/side-panel";
import { TrendBars } from "@/components/trend-bars";
import { longDate } from "@/lib/dates";
import { average, className, counted } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { Bell, BellStudent, ClassRow, Trend } from "@/lib/types";

export const metadata: Metadata = { title: "Early Bell" };

const asPoints = (trend: Trend) => trend.points.map(({ label, percent }) => ({ label, value: percent }));

/** The average of these students in each week. Every student has the same last school weeks. */
function together(students: BellStudent[]) {
  const weeks = students[0]?.attendance.points.map(({ label }) => label) ?? [];
  return weeks.map((label) => ({
    label,
    value: average(
      students.map(({ attendance }) => attendance.points.find((point) => point.label === label)?.percent ?? null),
    ),
  }));
}

function Reasons({ student }: { student: BellStudent }) {
  return (
    <ul className="mt-3 space-y-1.5 leading-7">
      {student.reasons.map((reason) => (
        <li key={reason} className="flex gap-3">
          <span aria-hidden="true" className="mt-2.5 size-2 shrink-0 rounded-full bg-brick" />
          {reason}
        </li>
      ))}
      {student.reasons.length === 0 && <li className="text-soft">No single reason stands out.</li>}
    </ul>
  );
}

/** One student in large: the score on its scale, and both trends with their values. */
function Closer({ student }: { student: BellStudent }) {
  const small = "font-sans text-sm font-medium tracking-normal";
  return (
    <>
      <p className="font-mono text-sm text-soft">Class {student.class_name}, roll number {student.roll_no}</p>
      <h2 className="mt-1 pr-12 text-3xl">{student.full_name}</h2>
      <div className="mt-6 space-y-9 border-t border-rule pt-6">
        <section>
          <h3 className={small}>The model’s estimate, from 0 to 1</h3>
          <p className="my-2 font-mono text-3xl">{student.score.toFixed(2)}</p>
          <Progress percent={student.score * 100} look="bg-brick" />
          <Reasons student={student} />
          <p className="mt-3 text-sm text-soft">An estimate from demo data. Talk to the student before deciding anything.</p>
        </section>
        <section>
          <h3 className={`mb-5 ${small}`}>Attendance each school week, in percent</h3>
          {student.attendance.points.length > 0 ? <LineChart points={asPoints(student.attendance)} /> : <p>No records yet</p>}
        </section>
        <section>
          <h3 className={`mb-3 ${small}`}>Average marks in each exam</h3>
          {student.marks.points.length > 0 ? <Columns points={asPoints(student.marks)} /> : <p>No records yet</p>}
        </section>
      </div>
    </>
  );
}

function Line({ student, order }: { student: BellStudent; order: number }) {
  const question = `What is ${student.full_name}'s attendance in ${student.class_name}?`;
  const [first, ...rest] = student.full_name.split(" ");
  return (
    <li
      style={{ "--i": order } as React.CSSProperties}
      className="grid animate-arrive grid-cols-[2.75rem_1fr] border-b border-rule transition-colors last:border-0 hover:bg-accent-wash/50 sm:grid-cols-[4.5rem_1fr]"
    >
      <p className="border-r-2 border-margin pt-7 pr-2 text-right font-mono text-sm text-soft sm:pr-4">
        <span className="sr-only">Roll number </span>
        {student.roll_no}
      </p>
      <div className="grid min-w-0 gap-x-10 gap-y-5 py-6 pr-4 pl-4 sm:pr-6 sm:pl-8 xl:grid-cols-[minmax(0,1.5fr)_auto_auto]">
        <div>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <h2 className="text-2xl">{student.full_name}</h2>
            <span className="font-mono text-sm text-soft">{student.class_name}</span>
            <Status kind="risk">Flagged {student.score.toFixed(2)}</Status>
            {student.absent_last_day && <Status kind="attention">Absent on the last marked day</Status>}
          </div>
          <Reasons student={student} />
          <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2">
            <SidePanel
              name={`${student.full_name}, a closer look`}
              open={
                <>
                  Look closer
                  <span className="sr-only"> at {student.full_name}</span>
                  <Next className="size-3.5" />
                </>
              }
            >
              <Closer student={student} />
            </SidePanel>
            <Link href={`/ask?q=${encodeURIComponent(question)}`} className="link inline-flex min-h-11 items-center text-sm">
              Ask about {first}
              <span className="sr-only"> {rest.join(" ")}</span>
            </Link>
          </div>
        </div>
        <div className="flex flex-wrap gap-x-10 gap-y-5 xl:contents">
          <div className="w-56">
            <TrendBars
              line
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

/** The morning in figures: how many, where, and how their attendance has moved. */
function Morning({ bell, shown, chosen, scored }: { bell: Bell; shown: BellStudent[]; chosen?: string; scored: Map<string, number> }) {
  const falling = (key: "attendance" | "marks") => shown.filter((one) => one[key].direction === "falling").length;
  const figures = [
    { value: shown.filter((one) => one.absent_last_day).length, name: "absent on the last marked day" },
    { value: falling("attendance"), name: "with attendance going down" },
    { value: falling("marks"), name: "with marks going down" },
  ];
  const classes = bell.classes.map((name) => ({
    name,
    count: bell.students.filter((one) => one.class_name === name).length,
    of: scored.get(name) ?? 0,
  }));
  const whole = chosen ? (scored.get(chosen) ?? 0) : bell.students_scored;
  return (
    <section aria-label="This morning in figures" className="sheet mb-8 grid gap-px overflow-hidden bg-rule lg:grid-cols-[1.15fr_1fr]">
      <div className="bg-sheet p-5 sm:p-6">
        <div className="flex flex-wrap items-center gap-x-8 gap-y-5">
          <Ring
            parts={[
              { value: shown.length, look: "stroke-brick" },
              { value: whole - shown.length, look: "stroke-rule" },
            ]}
          >
            <span className="block text-4xl font-semibold"><Count value={shown.length} /></span>
            <span className="text-xs text-soft">of {whole} scored</span>
          </Ring>
          <ul className="space-y-3">
            {figures.map(({ value, name }) => (
              <li key={name} className="grid grid-cols-[2.25rem_1fr] items-baseline">
                <span className="text-2xl font-semibold"><Count value={value} /></span>
                <span>{name}</span>
              </li>
            ))}
          </ul>
        </div>
        {!chosen && classes.length > 1 && (
          <div className="mt-6 border-t border-rule pt-5">
            <h2 id="by-class" className="mb-3 font-sans text-sm font-medium tracking-normal">Flagged, of the students scored in each class</h2>
            <ul aria-labelledby="by-class" className="space-y-2.5">
              {classes.map(({ name, count, of }, at) => (
                <li key={name} className="grid grid-cols-[3rem_1fr_4.5rem] items-center gap-3 text-sm">
                  <span className="font-mono">{name}</span>
                  <Progress percent={of ? (count / of) * 100 : 0} look="bg-brick" order={at} />
                  <span>{count} of {of}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
      <div className="min-w-0 bg-sheet p-5 sm:p-6">
        <h2 className="mb-6 font-sans text-sm font-medium tracking-normal">
          Average attendance of these students each school week, in percent
        </h2>
        <LineChart points={together(shown)} />
      </div>
    </section>
  );
}

export default async function EarlyBell({ searchParams }: PageProps<"/early-bell">) {
  await only("teacher", "admin");
  const [bell, classes, { class: wanted }] = await Promise.all([get<Bell>("/early-bell"), get<ClassRow[]>("/classes"), searchParams]);
  // The list for a class has one entry for each student with a score. Only their number is used here.
  const scored = new Map(
    await Promise.all(classes.filter((one) => bell.classes.includes(className(one))).map(async (one) => [className(one), (await get<unknown[]>(`/classes/${one.id}/risk`)).length] as const)),
  );
  const chosen = bell.classes.find((name) => name === wanted);
  const shown = bell.students.filter((student) => !chosen || student.class_name === chosen);
  return (
    <Page
      title="Early Bell"
      top={longDate(new Date())}
      mark={<BellMark ring className="size-10 sm:size-12" />}
      intro={
        <>
          <p>
            {shown.length === 0
              ? "Nobody is flagged today."
              : `${counted(shown.length, "student")} to check on, strongest signals first.`}
            {bell.last_school_day && ` The register was last marked on ${longDate(bell.last_school_day)}.`}
          </p>
          <p className="mt-1 text-base text-soft">The score is a model’s estimate from demo data, not a verdict.</p>
        </>
      }
      tabs={
        bell.classes.length > 1 && (
          <Tabs
            label="Class"
            tabs={[undefined, ...bell.classes].map((name) => ({
              href: name ? `/early-bell?class=${name}` : "/early-bell",
              name: name ?? "All classes",
              chosen: name === chosen,
            }))}
          />
        )
      }
    >
      {/* Another class is another list: the figures and charts start again. */}
      <div key={chosen ?? "all"}>
        {shown.length > 0 ? (
          <>
            <Morning bell={bell} shown={shown} chosen={chosen} scored={scored} />
            <ol className="sheet overflow-hidden">
              {shown.map((student, at) => (
                <Line key={student.student_id} student={student} order={at} />
              ))}
            </ol>
          </>
        ) : (
          <Empty art="register" title={bell.students_scored === 0 ? "Nothing to score yet" : "A quiet morning"}>
            {bell.students_scored === 0
              ? "No student here has a learning record yet."
              : "No student here is above the model’s limit. That is not a promise that everyone is fine."}
          </Empty>
        )}
      </div>
      {bell.note && (
        <div className="mt-8 max-w-3xl space-y-2 text-sm leading-6 text-soft">
          <p>{bell.note}</p>
          <p>
            Reasons come from the risk model’s data: {bell.data_label} Trends come from the school’s own
            register and exams. Attendance compares the last three school weeks with the three before;
            marks compare the last two exams, in the subjects that you may see. Less than 5 points is called steady.
          </p>
          <p className="font-mono text-xs">Risk model {bell.model_version}</p>
        </div>
      )}
    </Page>
  );
}
