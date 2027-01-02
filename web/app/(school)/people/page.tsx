import type { Metadata } from "next";
import { Page, Tabs } from "@/components/page";
import { type Entry, PeopleList } from "@/components/people-list";
import { className } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { Assignment, ClassRow, ParentLink, Person, Student, Subject } from "@/lib/types";

export const metadata: Metadata = { title: "People" };

const SHOW = { students: "Students", teachers: "Teachers", parents: "Parents" } as const;
type Show = keyof typeof SHOW;

const some = (lines: string[]) => (lines.length ? lines : ["None"]);

export default async function People({ searchParams }: PageProps<"/people">) {
  await only("admin");
  const asked = await searchParams;
  const show: Show = typeof asked.show === "string" && asked.show in SHOW ? (asked.show as Show) : "students";
  const [users, students, classes, links, assignments, subjects] = await Promise.all([
    get<Person[]>("/users"),
    get<Student[]>("/students"),
    get<ClassRow[]>("/classes"),
    get<ParentLink[]>("/parent-links"),
    get<Assignment[]>("/teacher-assignments"),
    get<Subject[]>("/subjects"),
  ]);
  const places = new Map(classes.map((one) => [one.id, className(one)]));
  const user = new Map(users.map((one) => [one.id, one]));
  const student = new Map(students.map((one) => [one.id, one]));
  const subject = new Map(subjects.map((one) => [one.id, one.name]));
  const place = (id: number) => places.get(id) ?? "";
  const login = (one: Person) => (one.is_active ? "Can log in" : "Login switched off");
  const staff = (role: Person["role"]) => users.filter((one) => one.role === role);

  const views: Record<Show, { head: string[]; numbers?: string; people: () => Entry[] }> = {
    students: {
      head: ["Name", "Class", "Admission number", "Parent"],
      numbers: "Roll",
      people: () =>
        students.map((one) => {
          const parents = links.flatMap((link) => (link.student_id === one.id ? [user.get(link.parent_id)!] : []));
          return {
            key: String(one.id),
            name: one.full_name,
            roll: one.roll_no,
            places: [place(one.class_id)],
            cells: [place(one.class_id), one.admission_no, some(parents.map((each) => each.full_name)).join(", ")],
            facts: [
              { name: "Class", lines: [`${place(one.class_id)}, roll number ${one.roll_no}`] },
              { name: "Admission", lines: [one.admission_no] },
              { name: "Parents", lines: some(parents.flatMap((each) => [each.full_name, each.email])) },
            ],
            ask: `What is ${one.full_name}'s attendance in ${place(one.class_id)}?`,
          };
        }),
    },
    teachers: {
      head: ["Name", "Teaches", "Email"],
      people: () =>
        staff("teacher").map((one) => {
          const own = assignments.filter((each) => each.teacher_id === one.id);
          const lessons = some(own.map((each) => `${subject.get(each.subject_id)} ${place(each.class_id)}`));
          return {
            key: String(one.id),
            name: one.full_name,
            places: [...new Set(own.map((each) => place(each.class_id)))],
            cells: [lessons.join(", "), one.email],
            facts: [{ name: "Teaches", lines: lessons }, { name: "Email", lines: [one.email] }, { name: "Account", lines: [login(one)] }],
          };
        }),
    },
    parents: {
      head: ["Name", "Children", "Email"],
      people: () =>
        staff("parent").map((one) => {
          const own = links.flatMap((link) => (link.parent_id === one.id ? [student.get(link.student_id)!] : []));
          const children = some(own.map((each) => `${each.full_name} (${place(each.class_id)})`));
          return {
            key: String(one.id),
            name: one.full_name,
            places: [...new Set(own.map((each) => place(each.class_id)))],
            cells: [children.join(", "), one.email],
            facts: [{ name: "Children", lines: children }, { name: "Email", lines: [one.email] }, { name: "Account", lines: [login(one)] }],
          };
        }),
    },
  };
  const count = { students: students.length, teachers: staff("teacher").length, parents: staff("parent").length };
  const { head, numbers, people } = views[show];
  return (
    <Page
      title="People"
      intro="Everyone in the school’s register. Press a name to see more. Names and emails are invented."
      tabs={
        <Tabs
          label="Kind of people"
          tabs={(Object.keys(SHOW) as Show[]).map((key) => ({
            href: `/people?show=${key}`,
            name: `${SHOW[key]} ${count[key]}`,
            chosen: key === show,
          }))}
        />
      }
    >
      <PeopleList key={show} caption={SHOW[show]} head={head} numbers={numbers} people={people()} classes={[...places.values()]} />
    </Page>
  );
}
