import type { Metadata } from "next";
import Link from "next/link";
import { Page, Register } from "@/components/page";
import { longDate, shortDate } from "@/lib/dates";
import { className, counted } from "@/lib/school";
import { get, getSchool, only } from "@/lib/server";
import type { Bell, ClassRow, FullNotice, IndexStatus, Mark, Person, Student } from "@/lib/types";

export const metadata: Metadata = { title: "Overview" };

const more = "inline-flex min-h-11 items-center font-medium underline decoration-marigold decoration-2 underline-offset-4";

export default async function Overview() {
  await only("admin");
  const [school, classes, students, users, notices, index, bell] = await Promise.all([
    getSchool(),
    get<ClassRow[]>("/classes"),
    get<Student[]>("/students"),
    get<Person[]>("/users"),
    get<FullNotice[]>("/notices"),
    get<IndexStatus[]>("/notices/index"),
    get<Bell>("/early-bell"),
  ]);
  const day = bell.last_school_day;
  const marks = await Promise.all(
    classes.map((one) => (day ? get<Mark[]>(`/classes/${one.id}/attendance?day=${day}`) : [])),
  );
  const people = (role: string) => users.filter((user) => user.role === role).length;
  const searchable = index.filter((one) => one.parts > 0 && one.replaced_by === null).length;
  const figures: [number, string][] = [
    [students.length, "students"],
    [people("teacher"), "teachers"],
    [people("parent"), "parents"],
    [classes.length, "classes"],
  ];
  return (
    <Page title={school.name} intro={`${school.city}. Today is ${longDate(new Date())}.`}>
      <dl className="mt-8 grid grid-cols-2 border-y border-ink sm:grid-cols-4">
        {figures.map(([number, what]) => (
          <div key={what} className="flex flex-col-reverse border-rule py-5 pl-5 odd:pl-0 even:border-l sm:border-l sm:pl-6 sm:odd:pl-6 sm:first:border-l-0 sm:first:pl-0">
            <dt className="mt-1 text-soft">{what}</dt>
            <dd className="font-mono text-4xl tracking-tight">{number}</dd>
          </div>
        ))}
      </dl>

      <h2 className="mt-14 text-2xl">Classes</h2>
      <p className="mt-2 mb-4 max-w-2xl leading-7 text-soft">
        {day ? `Attendance is from ${longDate(day)}, the last day marked.` : "No attendance has been marked yet."}{" "}
        Flags are a model’s estimate from demo data, not a verdict.
      </p>
      <Register
        caption="Attendance and flags of each class"
        head={["Class", "Students", "Present", "Late", "Absent", "Flagged"]}
        empty="No classes have been entered yet."
        lines={classes.map((one, at) => {
          const count = (status: string) =>
            marks[at]?.length ? String(marks[at].filter((mark) => mark.status === status).length) : "Not marked";
          const name = className(one);
          return {
            key: one.id,
            cells: [
              { text: name },
              { text: String(students.filter((student) => student.class_id === one.id).length), mono: true },
              ...["present", "late", "absent"].map((status) => ({ text: count(status), mono: true })),
              { text: String(bell.students.filter((student) => student.class_name === name).length), mono: true },
            ],
          };
        })}
      />
      <p className="mt-3 flex flex-wrap gap-x-8">
        <Link href="/classes" className={more}>Open the classes</Link>
        <Link href="/early-bell" className={more}>See who is flagged, and why</Link>
      </p>

      <h2 className="mt-14 text-2xl">Latest notices</h2>
      <p className="mt-2 mb-4 max-w-2xl leading-7 text-soft">
        The assistant can answer from {searchable} of {counted(notices.length, "notice")}. The others were
        replaced by newer ones or are not indexed.
      </p>
      <ul className="border-t border-rule">
        {notices.slice(0, 4).map((notice) => (
          <li key={notice.id} className="flex flex-wrap items-baseline justify-between gap-x-6 border-b border-rule py-3">
            <span className="font-medium">{notice.title}</span>
            <span className="font-mono text-sm text-soft">{shortDate(notice.published_on)}</span>
          </li>
        ))}
        {notices.length === 0 && <li className="border-b border-rule py-6 text-soft">No notices yet.</li>}
      </ul>
      <p className="mt-3">
        <Link href="/notices" className={more}>Manage notices</Link>
      </p>
    </Page>
  );
}
