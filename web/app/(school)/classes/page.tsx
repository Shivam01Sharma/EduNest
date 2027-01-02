import type { Metadata } from "next";
import Link from "next/link";
import { ClassForm } from "@/components/class-form";
import { ClassSubjects } from "@/components/class-subjects";
import { Progress, Status } from "@/components/charts";
import { Empty } from "@/components/empty";
import { Arrow } from "@/components/icons";
import { Page, Register, Tabs } from "@/components/page";
import { SubjectDesk } from "@/components/subject-desk";
import { Timetable } from "@/components/timetable";
import { longDate } from "@/lib/dates";
import { className, counted } from "@/lib/school";
import { ApiError, get, only } from "@/lib/server";
import type { Assignment, ClassRow, ClassTeachers, Department, Mark, Me, Person, Slot, Student, Subject } from "@/lib/types";

export const metadata: Metadata = { title: "Classes" };

const STATUS = { present: "Present", late: "Late", absent: "Absent" };
const VIEWS = { students: "Students", subjects: "Subjects and teachers", week: "Timetable" } as const;
type View = keyof typeof VIEWS;

const teachersOf = async () => (await get<Person[]>("/users?role=teacher")).filter((one) => one.is_active).map((one) => ({ id: one.id, name: one.full_name }));

function ShelfTabs({ chosen }: { chosen: "shelf" | "subjects" }) {
  return (
    <Tabs
      label="Classes and subjects"
      tabs={[
        { href: "/classes", name: "Classes", chosen: chosen === "shelf" },
        { href: "/classes?show=subjects", name: "Subjects and departments", chosen: chosen === "subjects" },
      ]}
    />
  );
}

/** The shelf: one register for each class, with its name on the cover. */
async function Shelf({ me, classes }: { me: Me; classes: ClassRow[] }) {
  const admin = me.role === "admin";
  const [students, assignments, subjects, teachers] = await Promise.all([
    get<Student[]>("/students"),
    get<Assignment[]>("/teacher-assignments"),
    get<Subject[]>("/subjects"),
    admin ? teachersOf() : [],
  ]);
  return (
    <Page
      title="Classes"
      intro={`${counted(classes.length, "register")} on the shelf, one for each class. Open one to see its students, teachers and week.`}
      tabs={admin && <ShelfTabs chosen="shelf" />}
    >
      {admin && (
        <div className="mb-6 flex justify-end">
          <ClassForm teachers={teachers} />
        </div>
      )}
      {classes.length === 0 ? (
        <Empty art="register" title="No classes yet">
          {admin ? "Add the first class. Then add subjects, teachers and students." : "The school office has not given you a class yet."}
        </Empty>
      ) : (
        <ul className="grid grid-cols-2 gap-x-4 gap-y-8 border-b-[0.875rem] border-[#c5d5d9] dark:border-[#35505a] px-1 sm:gap-x-7 sm:px-2 lg:grid-cols-4">
          {classes.map((one, at) => {
            const own = students.filter((student) => student.class_id === one.id).length;
            const taught = [...new Set(assignments.flatMap((each) => (each.class_id === one.id ? [each.subject_id] : [])))];
            const mine = one.class_teacher_id === me.user_id ? "Your class" : taught.map((id) => subjects.find((each) => each.id === id)?.name).join(", ");
            return (
              <li key={one.id} style={{ "--i": at } as React.CSSProperties} className="animate-arrive">
                <Link
                  href={`/classes?class=${className(one)}`}
                  data-cloth={at % 5}
                  className="group relative flex h-full min-h-64 flex-col rounded-t-sm rounded-tr-xl border border-rule bg-sheet pt-8 pr-3 pb-4 pl-8 sm:min-h-80 sm:pr-5 sm:pb-5 sm:pl-10 shadow-[0_14px_28px_-18px_rgb(var(--shade)/0.5)] transition-transform duration-200 ease-page hover:-translate-y-2"
                >
                  <span aria-hidden="true" className="absolute inset-y-0 left-0 w-5 rounded-tl-sm bg-(--cloth)" />
                  <span aria-hidden="true" className="absolute -top-0 right-7 h-16 w-4 bg-marigold [clip-path:polygon(0_0,100%_0,100%_100%,50%_82%,0_100%)]" />
                  <span className="mt-6 block rounded-sm bg-paper px-2.5 pt-2 pb-3 sm:px-4">
                    <span className="block font-mono text-xs">Class register</span>
                    <span className="block font-serif text-4xl font-medium sm:text-5xl">{className(one)}</span>
                  </span>
                  <span className="mt-4 block leading-6">
                    <span className="block text-sm text-soft">Class teacher</span>
                    <span className="block font-medium break-words">{one.class_teacher ?? "Not chosen yet"}</span>
                  </span>
                  <span className="mt-3 block leading-7">
                    {counted(own, "student")}
                    <br />
                    {me.role === "teacher" && !me.level ? mine || "For today, or your department" : counted(taught.length, "subject")}
                  </span>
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

async function Subjects() {
  const [subjects, departments, teachers] = await Promise.all([get<Subject[]>("/subjects"), get<Department[]>("/departments"), teachersOf()]);
  return (
    <Page title="Classes" intro="Subjects belong to a department. Its head may read the marks of these subjects in every class, and never a risk score." tabs={<ShelfTabs chosen="subjects" />}>
      <SubjectDesk subjects={subjects} departments={departments} teachers={teachers} />
    </Page>
  );
}

/** Who was there on the last marked day. A head of department may not read this. */
async function lastDay(place: number): Promise<{ day: string | null; marks: Mark[]; allowed: boolean }> {
  const { day } = await get<{ day: string | null }>("/attendance/last-day");
  if (!day) return { day, marks: [], allowed: true };
  try {
    return { day, marks: await get<Mark[]>(`/classes/${place}/attendance?day=${day}`), allowed: true };
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return { day, marks: [], allowed: false };
    throw error;
  }
}

async function Students({ chosen }: { chosen: ClassRow }) {
  const name = className(chosen);
  const [students, { day, marks, allowed }] = await Promise.all([get<Student[]>(`/classes/${chosen.id}/students`), lastDay(chosen.id)]);
  const status = new Map(marks.map((mark) => [mark.student_id, mark.status]));
  const here = marks.filter((mark) => mark.status !== "absent").length;
  if (students.length === 0) {
    return <Empty art="register" title="No students in this class yet">The school office adds them on the page People, one by one or from a file.</Empty>;
  }
  return (
    <div className="grid overflow-hidden rounded-sm bg-sheet lg:grid-cols-[1.6fr_1fr]">
      <section aria-labelledby="students" className="min-w-0 px-4 py-6 sm:px-7">
        <h2 id="students" className="text-3xl">Students</h2>
        <Register
          caption={`Students of ${name}`}
          numbers="Roll"
          head={["Name", "Admission number", ...(allowed ? ["Last marked day"] : [])]}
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
                ...(allowed ? [{ text: words, node: mark === "absent" || mark === "late" ? <Status kind="attention">{words}</Status> : undefined, look: "text-soft" }] : []),
              ],
            };
          })}
        />
      </section>
      <div className="ruled border-rule px-4 py-6 [--line:2.75rem] max-lg:order-first max-lg:border-b sm:px-7 lg:border-l">
        <div className="bg-sheet pb-5 lg:sticky lg:top-6">
          <h2 className="text-3xl">In class</h2>
          {marks.length > 0 && day ? (
            <div className="mt-3">
              <p className="mb-3 leading-7">{here} of {marks.length} came on {longDate(day)}, the last day marked. Late counts as present.</p>
              <Progress percent={(here / marks.length) * 100} />
            </div>
          ) : (
            <p className="mt-3 text-soft">{allowed ? "No attendance has been marked yet." : "Attendance is shown to the teachers of this class."}</p>
          )}
        </div>
      </div>
    </div>
  );
}

export default async function Classes({ searchParams }: PageProps<"/classes">) {
  const me = await only("admin", "teacher");
  const admin = me.role === "admin";
  const [classes, asked] = await Promise.all([get<ClassRow[]>("/classes"), searchParams]);
  if (admin && asked.show === "subjects") return <Subjects />;
  const chosen = classes.find((one) => className(one) === asked.class);
  if (!chosen) return <Shelf me={me} classes={classes} />;
  const view: View = typeof asked.view === "string" && asked.view in VIEWS ? (asked.view as View) : "students";
  const name = className(chosen);
  const [students, slots, teachers, subjects, staff] = await Promise.all([
    get<Student[]>(`/classes/${chosen.id}/students`),
    get<Slot[]>(`/classes/${chosen.id}/timetable`),
    get<ClassTeachers>(`/classes/${chosen.id}/teachers`),
    get<Subject[]>("/subjects"),
    admin ? teachersOf() : [],
  ]);
  return (
    <Page
      title={`Class ${name}`}
      top={<Link href="/classes" className="link">Back to the shelf</Link>}
      intro={`Class teacher: ${teachers.class_teacher ?? "not chosen yet"}. ${counted(students.length, "student")}, ${counted(teachers.subjects.length, "subject")}.`}
      tabs={
        <Tabs
          label={`Pages of ${name}`}
          tabs={(Object.keys(VIEWS) as View[]).map((key) => ({ href: `/classes?class=${name}&view=${key}`, name: VIEWS[key], chosen: key === view }))}
        />
      }
    >
      <div className="mb-5 flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <nav aria-label="Other classes" className="flex flex-wrap items-center gap-x-1 text-soft">
          {classes.filter((one) => one.id !== chosen.id).map((one) => (
            <Link key={one.id} href={`/classes?class=${className(one)}&view=${view}`} className="grid min-h-11 min-w-11 place-items-center rounded-md px-2 font-mono text-sm text-link hover:bg-accent-wash">{className(one)}</Link>
          ))}
        </nav>
        {admin && <ClassForm key={chosen.id} teachers={staff} place={chosen} />}
      </div>
      <div key={`${chosen.id} ${view}`} data-cloth={classes.indexOf(chosen) % 5} className="animate-settle rounded-lg bg-(--cloth) p-2 sm:p-3">
        {view === "students" && <Students chosen={chosen} />}
        {view === "subjects" && (
          <section aria-labelledby="subjects" className="rounded-sm bg-sheet px-4 py-6 sm:px-7">
            <h2 id="subjects" className="text-3xl">Subjects and teachers</h2>
            <ClassSubjects place={chosen.id} name={name} admin={admin} subjects={subjects} own={teachers.subjects} teachers={staff} slots={slots} />
          </section>
        )}
        {view === "week" && (
          <section aria-labelledby="week" className="rounded-sm bg-sheet px-4 py-6 sm:px-7">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
              <h2 id="week" className="text-3xl">Week of {name}</h2>
              {admin && <Link href={`/timetable?class=${name}`} className="button-quiet">Change the timetable</Link>}
            </div>
            <Timetable slots={slots} name={name} />
          </section>
        )}
      </div>
    </Page>
  );
}
