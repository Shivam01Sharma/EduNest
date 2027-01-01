import type { Metadata } from "next";
import { type Line, Page, Register, Tabs } from "@/components/page";
import { className, counted } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { Assignment, ClassRow, ParentLink, Person, Student, Subject } from "@/lib/types";

export const metadata: Metadata = { title: "People" };

const SHOW = { students: "Students", teachers: "Teachers", parents: "Parents" } as const;
type Show = keyof typeof SHOW;

export default async function People({ searchParams }: PageProps<"/people">) {
  await only("admin");
  const asked = await searchParams;
  const show: Show = typeof asked.show === "string" && asked.show in SHOW ? (asked.show as Show) : "students";
  const find = typeof asked.find === "string" ? asked.find.trim().slice(0, 80) : "";
  const [users, students, classes, links, assignments, subjects] = await Promise.all([
    get<Person[]>("/users"),
    get<Student[]>("/students"),
    get<ClassRow[]>("/classes"),
    get<ParentLink[]>("/parent-links"),
    get<Assignment[]>("/teacher-assignments"),
    get<Subject[]>("/subjects"),
  ]);
  const places = new Map(classes.map((one) => [one.id, className(one)]));
  const names = new Map(users.map((user) => [user.id, user.full_name]));
  const child = new Map(students.map((one) => [one.id, `${one.full_name} (${places.get(one.class_id)})`]));
  const subject = new Map(subjects.map((one) => [one.id, one.name]));
  const joined = (values: (string | undefined)[]) => values.filter(Boolean).join(", ") || "None";

  const views: Record<Show, { head: string[]; numbers?: string; lines: () => Line[] }> = {
    students: {
      head: ["Name", "Class", "Admission number", "Parent"],
      numbers: "Roll",
      lines: () =>
        students.map((one) => ({
          key: one.id,
          number: one.roll_no,
          cells: [
            { text: one.full_name },
            { text: places.get(one.class_id) ?? "" },
            { text: one.admission_no, mono: true },
            { text: joined(links.filter((link) => link.student_id === one.id).map((link) => names.get(link.parent_id))) },
          ],
        })),
    },
    teachers: {
      head: ["Name", "Teaches", "Email"],
      lines: () =>
        users
          .filter((user) => user.role === "teacher")
          .map((user) => ({
            key: user.id,
            cells: [
              { text: user.full_name },
              {
                text: joined(
                  assignments
                    .filter((one) => one.teacher_id === user.id)
                    .map((one) => `${subject.get(one.subject_id)} ${places.get(one.class_id)}`),
                ),
              },
              { text: user.email + (user.is_active ? "" : " (login switched off)"), mono: true },
            ],
          })),
    },
    parents: {
      head: ["Name", "Children", "Email"],
      lines: () =>
        users
          .filter((user) => user.role === "parent")
          .map((user) => ({
            key: user.id,
            cells: [
              { text: user.full_name },
              { text: joined(links.filter((link) => link.parent_id === user.id).map((link) => child.get(link.student_id))) },
              { text: user.email + (user.is_active ? "" : " (login switched off)"), mono: true },
            ],
          })),
    },
  };
  const { head, numbers, lines } = views[show];
  const everyone = lines();
  const wanted = find.toLowerCase();
  const found = everyone.filter((line) => line.cells.some((cell) => cell.text.toLowerCase().includes(wanted)));
  return (
    <Page title="People" intro="Everyone in the school’s register. Names and emails are invented.">
      <Tabs
        label="Kind of people"
        tabs={(Object.keys(SHOW) as Show[]).map((key) => ({
          href: `/people?show=${key}`,
          name: SHOW[key],
          chosen: key === show,
        }))}
      />
      <form action="/people" className="flex flex-wrap items-end gap-x-4 gap-y-2 border-b border-rule py-4">
        <input type="hidden" name="show" value={show} />
        <label className="grow sm:max-w-sm">
          <span className="block text-sm text-soft">Find by name, class or any other word</span>
          <input
            key={`${show} ${find}`}
            type="search"
            name="find"
            defaultValue={find}
            maxLength={80}
            className="h-11 w-full border-b-2 border-edge bg-transparent"
          />
        </label>
        <button className="h-11 border border-ink px-5 font-medium hover:bg-wash">Find</button>
        <p role="status" className="ml-auto self-center font-mono text-sm text-soft">
          {find ? `${found.length} of ${everyone.length}` : counted(everyone.length, "person", "people")}
        </p>
      </form>
      <Register
        caption={SHOW[show]}
        head={head}
        numbers={numbers}
        lines={found}
        empty={find ? `Nobody here matches “${find}”.` : "Nobody has been entered yet."}
      />
    </Page>
  );
}
