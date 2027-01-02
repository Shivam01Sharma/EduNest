import type { Metadata } from "next";
import Link from "next/link";
import { Progress, Status } from "@/components/charts";
import { Empty } from "@/components/empty";
import { Arrow } from "@/components/icons";
import { Page, Register, Tabs } from "@/components/page";
import { Timetable } from "@/components/timetable";
import { longDate } from "@/lib/dates";
import { className, counted } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { Assignment, ClassRow, Mark, Person, Slot, Student, Subject } from "@/lib/types";

export const metadata: Metadata = { title: "Classes" };

const STATUS = { present: "Present", late: "Late", absent: "Absent" };

/** The shelf: one register for each class, with its name on the cover. */
async function Shelf({ classes }: { classes: ClassRow[] }) {
  const [students, assignments] = await Promise.all([get<Student[]>("/students"), get<Assignment[]>("/teacher-assignments")]);
  return (
    <Page title="Classes" intro={`${counted(classes.length, "register")} on the shelf, one for each class. Open one to see its students, teachers and week.`}>
      {classes.length === 0 ? (
        <Empty art="register" title="No classes yet">The shelf is empty until the first class is entered.</Empty>
      ) : (
        <ul className="grid grid-cols-2 gap-x-4 gap-y-8 border-b-[0.875rem] border-[#85591f] px-1 sm:gap-x-7 sm:px-2 lg:grid-cols-4">
          {classes.map((one, at) => {
            const own = students.filter((student) => student.class_id === one.id).length;
            const subjects = new Set(assignments.flatMap((each) => (each.class_id === one.id ? [each.subject_id] : []))).size;
            return (
              <li key={one.id} style={{ "--i": at } as React.CSSProperties} className="animate-arrive">
                <Link
                  href={`/classes?class=${className(one)}`}
                  data-cloth={at % 5}
                  className="group relative flex min-h-64 flex-col rounded-t-sm rounded-tr-xl bg-(--cloth) pt-8 pr-3 pb-4 pl-8 sm:min-h-80 sm:pr-5 sm:pb-5 sm:pl-10 text-white shadow-[0_14px_28px_-16px_rgb(var(--shade)/0.9)] ring-1 ring-white/20 transition-transform duration-200 ease-page hover:-translate-y-2"
                >
                  <span aria-hidden="true" className="absolute inset-y-0 left-0 w-5 rounded-tl-sm border-r border-white/35 bg-navy/30" />
                  <span aria-hidden="true" className="absolute -top-0 right-7 h-16 w-4 bg-marigold [clip-path:polygon(0_0,100%_0,100%_100%,50%_82%,0_100%)]" />
                  <span className="mt-6 block rounded-sm bg-[#faf8f3] px-2.5 pt-2 pb-3 text-navy sm:px-4">
                    <span className="block font-mono text-xs">Class register</span>
                    <span className="block font-serif text-4xl font-medium sm:text-5xl">{className(one)}</span>
                  </span>
                  <span className="mt-5 block leading-7">{counted(own, "student")}<br />{counted(subjects, "subject")}</span>
                  <span className="mt-auto flex items-center gap-2 pt-5 font-medium">
                    Open
                    <Arrow className="size-5 transition-transform duration-200 group-hover:translate-x-1.5" />
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </Page>
  );
}

export default async function Classes({ searchParams }: PageProps<"/classes">) {
  await only("admin");
  const [classes, { class: wanted }] = await Promise.all([get<ClassRow[]>("/classes"), searchParams]);
  const chosen = classes.find((one) => className(one) === wanted);
  if (!chosen) return <Shelf classes={classes} />;
  const name = className(chosen);
  const [students, slots, assignments, teachers, subjects, { day }] = await Promise.all([
    get<Student[]>(`/classes/${chosen.id}/students`),
    get<Slot[]>(`/classes/${chosen.id}/timetable`),
    get<Assignment[]>("/teacher-assignments"),
    get<Person[]>("/users?role=teacher"),
    get<Subject[]>("/subjects"),
    get<{ day: string | null }>("/attendance/last-day"),
  ]);
  const marks = day ? await get<Mark[]>(`/classes/${chosen.id}/attendance?day=${day}`) : [];
  const status = new Map(marks.map((mark) => [mark.student_id, mark.status]));
  const own = assignments.filter((one) => one.class_id === chosen.id);
  const here = marks.filter((mark) => mark.status !== "absent").length;
  return (
    <Page
      title={`Class ${name}`}
      top={<Link href="/classes" className="link">Back to the shelf</Link>}
      intro={`${counted(students.length, "student")}, ${counted(own.length, "subject")}`}
      tabs={
        <Tabs
          label="Class"
          tabs={classes.map((one) => ({ href: `/classes?class=${className(one)}`, name: className(one), chosen: one.id === chosen.id }))}
        />
      }
    >
      <div key={chosen.id} className="space-y-10">
        {/* The open book: students on the left page, subjects and teachers on the right one. */}
        <div data-cloth={classes.indexOf(chosen) % 5} className="rounded-lg bg-(--cloth) p-2 sm:p-3">
          <div className="grid overflow-hidden rounded-sm bg-sheet lg:grid-cols-[1.35fr_1fr]">
            <section aria-labelledby="students" className="min-w-0 px-4 py-6 sm:px-7 lg:shadow-[inset_-18px_0_22px_-20px_rgb(var(--shade)/0.6)]">
              <h2 id="students" className="text-3xl">Students</h2>
              {students.length === 0 ? (
                <p className="mt-3 text-soft">No students have been entered yet.</p>
              ) : (
                <Register
                  caption={`Students of ${name}`}
                  numbers="Roll"
                  head={["Name", "Admission number", "Last marked day"]}
                  empty=""
                  lines={students.map((one) => {
                    const mark = status.get(one.id);
                    const words = mark ? STATUS[mark] : "Not marked";
                    return {
                      key: one.id,
                      number: one.roll_no,
                      cells: [
                        { text: one.full_name },
                        { text: one.admission_no, mono: true },
                        { text: words, node: mark === "absent" || mark === "late" ? <Status kind="attention">{words}</Status> : undefined, look: "text-soft" },
                      ],
                    };
                  })}
                />
              )}
            </section>
            <div className="ruled border-rule px-4 py-6 [--line:2.75rem] max-lg:border-t sm:px-7 lg:shadow-[inset_18px_0_22px_-20px_rgb(var(--shade)/0.6)]">
              <div className="bg-sheet pb-5 lg:sticky lg:top-6">
              <h2 className="text-3xl">Subjects and teachers</h2>
              <dl className="mt-4 border-t border-rule">
                {own.map((one) => (
                  <div key={one.subject_id} className="flex justify-between gap-4 border-b border-rule py-3">
                    <dt className="text-soft">{subjects.find((subject) => subject.id === one.subject_id)?.name}</dt>
                    <dd className="text-right font-medium">{teachers.find((teacher) => teacher.id === one.teacher_id)?.full_name}</dd>
                  </div>
                ))}
              </dl>
              <h2 className="mt-10 text-3xl">In class</h2>
              {marks.length > 0 && day ? (
                <div className="mt-3">
                  <p className="mb-3 leading-7">{here} of {marks.length} came on {longDate(day)}, the last day marked. Late counts as present.</p>
                  <Progress percent={(here / marks.length) * 100} />
                </div>
              ) : (
                <p className="mt-3 text-soft">No attendance has been marked yet.</p>
              )}
              </div>
            </div>
          </div>
        </div>
        <section aria-labelledby="week" className="sheet p-5 sm:p-6">
          <h2 id="week" className="mb-3 text-3xl">Week of {name}</h2>
          <Timetable slots={slots} name={name} />
        </section>
      </div>
    </Page>
  );
}
