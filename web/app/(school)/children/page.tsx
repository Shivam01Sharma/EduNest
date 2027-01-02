import type { Metadata } from "next";
import { AttendanceMonths } from "@/components/attendance-months";
import { Columns, Count, LineChart, Progress, Ring, Spark } from "@/components/charts";
import { DayLine } from "@/components/day-line";
import { Calendar, Clock, Marks, Next } from "@/components/icons";
import { Reveal } from "@/components/motion";
import { Page, Register, Tabs } from "@/components/page";
import { Timetable } from "@/components/timetable";
import { shortDate } from "@/lib/dates";
import { average, className, counted, weekdayToday } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { Attendance, ClassRow, Mark, Result, Slot, Student, Subject } from "@/lib/types";

export const metadata: Metadata = { title: "Children" };

/** The share of days attended in each month. Late counts as attended, as in the school's own total. */
function byMonth(records: Mark[]) {
  return [...Map.groupBy(records, (one) => one.day.slice(0, 7))].map(([month, days]) => ({
    label: new Intl.DateTimeFormat("en-GB", { month: "short", timeZone: "UTC" }).format(new Date(`${month}-01`)),
    value: Math.round((days.filter((one) => one.status !== "absent").length / days.length) * 1000) / 10,
  }));
}

const percent = (one: Result) => (one.marks / one.max_marks) * 100;

const DAYS_BY = [
  { key: "present", name: "Present", letter: "P", ring: "stroke-accent", box: "bg-accent text-sheet" },
  { key: "late", name: "Late", letter: "L", ring: "stroke-accent/45", box: "border border-accent" },
  { key: "absent", name: "Absent", letter: "A", ring: "stroke-marigold", box: "bg-marigold text-navy" },
] as const;

/** A tile with one figure that leads to its part of the page. */
function Tile({ href, Mark, name, note, children, trend }: {
  href: string;
  Mark: typeof Clock;
  name: string;
  note: string;
  children: React.ReactNode;
  trend?: React.ReactNode;
}) {
  return (
    <a href={href} className="group flex flex-col bg-sheet p-5 transition-colors hover:bg-accent-wash focus-visible:z-10">
      <span className="flex items-center gap-2 text-sm font-medium">
        <Mark className="size-5 text-accent" />
        {name}
        <Next className="ml-auto size-4 text-soft transition-transform group-hover:translate-x-1" />
      </span>
      <span className="mt-3 flex items-end justify-between gap-4 pr-1">
        <span className="text-4xl font-semibold tracking-tight">{children}</span>
        {trend}
      </span>
      <span className="mt-2 text-sm text-soft">{note}</span>
    </a>
  );
}

export default async function Children({ searchParams }: PageProps<"/children">) {
  await only("parent");
  const [children, classes, { child: wanted }] = await Promise.all([
    get<Student[]>("/students"),
    get<ClassRow[]>("/classes"),
    searchParams,
  ]);
  const child = children.find((one) => String(one.id) === wanted) ?? children[0];
  if (!child) {
    return (
      <Page title="Children" intro="No child is linked to your account yet. Please ask the school office.">
        {null}
      </Page>
    );
  }
  const place = (one: Student) => {
    const found = classes.find((row) => row.id === one.class_id);
    return found ? className(found) : "";
  };
  const [attendance, results, slots, subjects] = await Promise.all([
    get<Attendance>(`/students/${child.id}/attendance`),
    get<Result[]>(`/students/${child.id}/results`),
    get<Slot[]>(`/classes/${child.class_id}/timetable`),
    get<Subject[]>("/subjects"),
  ]);
  const { summary, records } = attendance;
  const last = records.at(-1);
  const months = byMonth(records);
  const exams = [...new Map(results.map((one) => [one.exam_name, one.exam_date]))];
  const averages = exams.map(([name]) => ({
    label: name,
    value: average(results.filter((one) => one.exam_name === name).map(percent)),
  }));
  const latest = averages.at(-1);
  const latestMarks = subjects.flatMap((subject) => {
    const one = results.find((row) => row.subject_id === subject.id && row.exam_name === latest?.label);
    return one ? [{ name: subject.name, value: Math.round(percent(one)) }] : [];
  });
  return (
    <Page
      title={child.full_name}
      intro={`Class ${place(child)}, roll number ${child.roll_no}`}
      tabs={
        children.length > 1 && (
          <Tabs
            label="Choose a child"
            tabs={children.map((one) => ({
              href: `/children?child=${one.id}`,
              name: `${one.full_name}, ${place(one)}`,
              chosen: one.id === child.id,
            }))}
          />
        )
      }
    >
      {/* A new child is a new page: the figures and charts start again. */}
      <div key={child.id} className="space-y-10">
        <nav aria-label="On this page" className="sheet grid gap-px overflow-hidden bg-rule md:grid-cols-3">
          <Tile
            href="#attendance"
            Mark={Calendar}
            name="Attendance"
            note={last ? `This school year, up to ${shortDate(last.day)}` : "No attendance has been marked yet"}
            trend={<Spark points={months} />}
          >
            {summary.attended_percent === null ? "–" : <Count value={summary.attended_percent} end="%" />}
          </Tile>
          <Tile
            href="#results"
            Mark={Marks}
            name="Results"
            note={latest ? `Average in ${latest.label}` : "No results have been entered yet"}
            trend={<Spark points={averages} />}
          >
            {latest?.value == null ? "–" : <Count value={latest.value} end="%" />}
          </Tile>
          <Tile
            href="#timetable"
            Mark={Clock}
            name="Timetable"
            note={`${counted(new Set(slots.map((one) => one.subject_name)).size, "subject")} in class ${place(child)}`}
          >
            <Count value={slots.length} />
            <span className="ml-2 text-base font-normal tracking-normal">periods a week</span>
          </Tile>
        </nav>

        <DayLine slots={slots} today={weekdayToday()} />

        <Reveal>
          <section aria-labelledby="attendance" className="sheet p-5 sm:p-6">
            <h2 id="attendance" className="text-3xl">Attendance</h2>
            {last && summary.attended_percent !== null ? (
              <>
                <div className="mt-6 mb-8 grid items-center gap-x-12 gap-y-8 lg:grid-cols-[auto_1fr]">
                  <div className="flex flex-wrap items-center gap-x-8 gap-y-5">
                    <Ring parts={DAYS_BY.map(({ key, ring }) => ({ value: summary[key], look: ring }))}>
                      <span className="block text-3xl font-semibold"><Count value={records.length} /></span>
                      <span className="text-xs text-soft">school days</span>
                    </Ring>
                    <ul className="space-y-2">
                      {DAYS_BY.map(({ key, name, letter, box }) => (
                        <li key={key} className="flex items-center gap-3">
                          <span aria-hidden="true" className={`grid size-6 place-items-center rounded-sm font-mono text-xs font-medium ${box}`}>{letter}</span>
                          <span className="w-16">{name}</span>
                          <span className="font-mono">{summary[key]}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div className="min-w-0">
                    <h3 className="mb-5 font-sans text-sm font-medium tracking-normal">Days attended each month, in percent</h3>
                    <LineChart points={months} />
                  </div>
                </div>
                <p className="mb-6 max-w-2xl leading-7">
                  Present on {summary.present} days, late on {summary.late} and absent on {summary.absent}, up
                  to {shortDate(last.day)}. A late day counts as attended.
                </p>
                <AttendanceMonths records={records} />
              </>
            ) : (
              <p className="mt-4 py-4 text-soft">No attendance has been marked yet.</p>
            )}
          </section>
        </Reveal>

        <Reveal>
          <section aria-labelledby="results" className="sheet p-5 sm:p-6">
            <h2 id="results" className="text-3xl">Results</h2>
            {latest && (
              <div className="mt-6 mb-8 grid gap-x-14 gap-y-10 lg:grid-cols-2">
                <div>
                  <h3 className="mb-3 font-sans text-sm font-medium tracking-normal">Average of all subjects in each exam</h3>
                  <Columns points={averages} />
                </div>
                <div>
                  <h3 className="mb-3 font-sans text-sm font-medium tracking-normal">{latest.label}, by subject</h3>
                  <ul className="space-y-3.5">
                    {latestMarks.map(({ name, value }, at) => (
                      <li key={name} className="grid grid-cols-[8.5rem_1fr_3rem] items-center gap-3 text-sm">
                        <span>{name}</span>
                        <Progress percent={value} order={at} />
                        <span className="text-right font-mono">{value}%</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
            <Register
              caption={`Exam results of ${child.full_name}`}
              head={["Subject", ...exams.map(([name]) => name)]}
              empty="No results have been entered yet."
              lines={
                exams.length === 0
                  ? []
                  : subjects.map((subject) => ({
                      key: subject.id,
                      cells: [
                        { text: subject.name },
                        ...exams.map(([name]) => {
                          const one = results.find((row) => row.subject_id === subject.id && row.exam_name === name);
                          return { text: one ? `${one.marks}/${one.max_marks}` : "No mark", mono: true };
                        }),
                      ],
                    }))
              }
            />
            {exams.length > 0 && (
              <p className="mt-3 text-sm text-soft">
                {exams.map(([name, day]) => `${name}: ${shortDate(day)}`).join(" · ")}
              </p>
            )}
          </section>
        </Reveal>

        <Reveal>
          <section aria-labelledby="timetable" className="sheet p-5 sm:p-6">
            <h2 id="timetable" className="mb-3 text-3xl">Timetable</h2>
            <Timetable slots={slots} name={place(child)} />
          </section>
        </Reveal>
      </div>
    </Page>
  );
}
