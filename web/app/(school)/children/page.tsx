import type { Metadata } from "next";
import { AttendanceMonths } from "@/components/attendance-months";
import { Page, Register, Tabs } from "@/components/page";
import { Timetable } from "@/components/timetable";
import { shortDate } from "@/lib/dates";
import { className } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { Attendance, ClassRow, Result, Slot, Student, Subject } from "@/lib/types";

export const metadata: Metadata = { title: "Children" };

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
  const exams = [...new Map(results.map((one) => [one.exam_name, one.exam_date]))];
  const sections = [["attendance", "Attendance"], ["results", "Results"], ["timetable", "Timetable"]];
  return (
    <Page title={child.full_name} intro={`Class ${place(child)}, roll number ${child.roll_no}`}>
      {children.length > 1 && (
        <Tabs
          label="Choose a child"
          tabs={children.map((one) => ({
            href: `/children?child=${one.id}`,
            name: `${one.full_name}, ${place(one)}`,
            chosen: one.id === child.id,
          }))}
        />
      )}
      <nav aria-label="On this page" className="mt-4 flex flex-wrap gap-x-6">
        {sections.map(([id, name]) => (
          <a key={id} href={`#${id}`} className="flex min-h-11 items-center font-medium underline decoration-edge underline-offset-4 hover:decoration-marigold hover:decoration-2">
            {name}
          </a>
        ))}
      </nav>

      <section aria-labelledby="attendance" className="mt-8">
        <h2 id="attendance" className="text-3xl">Attendance</h2>
        {last && summary.attended_percent !== null ? (
          <>
            <div className="mt-4 mb-8 flex flex-wrap items-end gap-x-10 gap-y-4">
              <p className="font-mono text-6xl tracking-tighter">{summary.attended_percent}%</p>
              <p className="max-w-md leading-7">
                Present on {summary.present} days, late on {summary.late} and absent on {summary.absent}, up
                to {shortDate(last.day)}. A late day counts as attended.
              </p>
            </div>
            <AttendanceMonths records={records} />
          </>
        ) : (
          <p className="mt-4 border-y border-rule py-8 text-soft">No attendance has been marked yet.</p>
        )}
      </section>

      <section aria-labelledby="results" className="mt-16">
        <h2 id="results" className="mb-3 text-3xl">Results</h2>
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

      <section aria-labelledby="timetable" className="mt-16">
        <h2 id="timetable" className="mb-3 text-3xl">Timetable</h2>
        <Timetable slots={slots} name={place(child)} />
      </section>
    </Page>
  );
}
