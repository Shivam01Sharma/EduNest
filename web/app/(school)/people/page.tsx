import type { Metadata } from "next";
import Link from "next/link";
import { AddPerson } from "@/components/add-person";
import { Count, Ring } from "@/components/charts";
import { Page, Tabs } from "@/components/page";
import { type Entry, PeopleList } from "@/components/people-list";
import { LEVELS } from "@/lib/roles";
import { className, counted } from "@/lib/school";
import { get, getSchool, only } from "@/lib/server";
import type { Assignment, ClassRow, Department, IdUse, ParentLink, Person, StudentRow, Subject } from "@/lib/types";

export const metadata: Metadata = { title: "People" };

const SHOW = { students: "Students", staff: "Staff", parents: "Parents" } as const;
type Show = keyof typeof SHOW;

const some = (lines: string[]) => (lines.length ? lines : ["None"]);

/** How many IDs are used. The words say the same as the ring. */
function Use({ show, used, of, word, note }: { show: Show; used: number; of: number; word: string; note: string }) {
  return (
    <Link href={`/people?show=${show}`} scroll={false} className="flex items-center gap-4 bg-sheet p-4 transition-colors hover:bg-accent-wash focus-visible:z-10 sm:p-5">
      <span className="-m-5 scale-[0.7]">
        <Ring parts={[{ value: used, look: "stroke-accent" }, { value: Math.max(0, of - used), look: "stroke-rule" }]}>
          <span className="block text-4xl font-semibold"><Count value={used} /></span>
        </Ring>
      </span>
      <span className="min-w-0">
        <span className="block font-serif text-xl font-medium">{SHOW[show]}</span>
        <span className="block leading-6">{used} of {of} {word}</span>
        <span className="block text-sm leading-6 text-soft">{note}</span>
      </span>
    </Link>
  );
}

export default async function People({ searchParams }: PageProps<"/people">) {
  await only("admin");
  const asked = await searchParams;
  const show: Show = typeof asked.show === "string" && asked.show in SHOW ? (asked.show as Show) : "students";
  const [school, users, students, classes, links, assignments, subjects, departments, ids] = await Promise.all([
    getSchool(),
    get<Person[]>("/users"),
    get<StudentRow[]>("/people/students"),
    get<ClassRow[]>("/classes"),
    get<ParentLink[]>("/parent-links"),
    get<Assignment[]>("/teacher-assignments"),
    get<Subject[]>("/subjects"),
    get<Department[]>("/departments"),
    get<IdUse>("/id-limits"),
  ]);
  const places = new Map(classes.map((one) => [one.id, className(one)]));
  const user = new Map(users.map((one) => [one.id, one]));
  const student = new Map(students.map((one) => [one.id, one]));
  const subject = new Map(subjects.map((one) => [one.id, one.name]));
  const place = (id: number) => places.get(id) ?? "";
  const status = (one: { is_active: boolean; must_change_password?: boolean }) =>
    !one.is_active ? "Switched off" : one.must_change_password ? "Starting password" : "Active";
  const login = (one: Person) => [one.login_name, ...(one.email ? [one.email] : [])];

  const views: Record<Show, { head: string[]; numbers?: string; people: () => Entry[] }> = {
    students: {
      head: ["Name", "Class", "Admission number", "Parent", "Status"],
      numbers: "Roll",
      people: () =>
        students.map((one) => {
          const parents = links.flatMap((link) => (link.student_id === one.id ? [user.get(link.parent_id)!] : []));
          return {
            kind: "student",
            id: one.id,
            name: one.full_name,
            roll: one.roll_no,
            places: [place(one.class_id)],
            status: status(one),
            cells: [place(one.class_id), one.admission_no, some(parents.map((each) => each.full_name)).join(", "), status(one)],
            facts: [
              { name: "Class", lines: [`${place(one.class_id)}, roll number ${one.roll_no}`] },
              { name: "Admission", lines: [one.admission_no] },
              { name: "Login name", lines: [one.login_name, "Student login opens later. This name is kept for it."] },
              { name: "Parents", lines: some(parents.flatMap((each) => [each.full_name, ...login(each)])) },
            ],
            ask: one.is_active ? `What is ${one.full_name}'s attendance in ${place(one.class_id)}?` : undefined,
            edit: { class_id: one.class_id, roll_no: one.roll_no, admission_no: one.admission_no },
          };
        }),
    },
    staff: {
      head: ["Name", "Level", "Teaches", "Login", "Status"],
      people: () =>
        users.filter((one) => one.role === "teacher" || one.role === "admin").map((one) => {
          const own = assignments.filter((each) => each.teacher_id === one.id);
          const lessons = some(own.map((each) => `${subject.get(each.subject_id)} ${place(each.class_id)}`));
          const levels = [
            ...(one.role === "admin" ? ["School admin"] : []),
            ...(one.level ? [LEVELS[one.level]] : []),
            ...departments.flatMap((each) => (each.head_id === one.id ? [`Head of ${each.name}`] : [])),
            ...classes.flatMap((each) => (each.class_teacher_id === one.id ? [`Class teacher ${className(each)}`] : [])),
          ];
          const level = levels.length ? levels : ["Teacher"];
          return {
            kind: one.role,
            id: one.id,
            name: one.full_name,
            places: [...new Set([...own.map((each) => place(each.class_id)), ...classes.flatMap((each) => (each.class_teacher_id === one.id ? [className(each)] : []))])],
            status: status(one),
            level: one.role === "admin" ? "admin" : one.level ?? (departments.some((each) => each.head_id === one.id) ? "head" : classes.some((each) => each.class_teacher_id === one.id) ? "class" : "teacher"),
            cells: [level.join(", "), lessons.join(", "), one.login_name, status(one)],
            facts: [{ name: "Level", lines: level }, { name: "Teaches", lines: lessons }, { name: "Login", lines: login(one) }, { name: "Status", lines: [status(one)] }],
            edit: { email: one.email ?? "", level: one.level },
            fixed: one.is_fixed,
          };
        }),
    },
    parents: {
      head: ["Name", "Children", "Login", "Status"],
      people: () =>
        users.filter((one) => one.role === "parent").map((one) => {
          const own = links.flatMap((link) => (link.parent_id === one.id ? [student.get(link.student_id)!] : []));
          const children = some(own.map((each) => `${each.full_name} (${place(each.class_id)})`));
          return {
            kind: "parent",
            id: one.id,
            name: one.full_name,
            places: [...new Set(own.map((each) => place(each.class_id)))],
            status: status(one),
            cells: [children.join(", "), one.login_name, status(one)],
            facts: [{ name: "Children", lines: children }, { name: "Login", lines: login(one) }, { name: "Status", lines: [status(one)] }],
            edit: { email: one.email ?? "", children: own.map((each) => each.id) },
            fixed: one.is_fixed,
          };
        }),
    },
  };
  const active = students.filter((one) => one.is_active);
  const linked = new Set(links.map((link) => link.student_id));
  const withParent = active.filter((one) => linked.has(one.id)).length;
  const count = {
    students: students.length,
    staff: users.filter((one) => one.role !== "parent").length,
    parents: users.filter((one) => one.role === "parent").length,
  };
  const { head, numbers, people } = views[show];
  const rooms = classes.map((one) => ({ id: one.id, name: className(one) }));
  const children = active.map((one) => ({ id: one.id, name: one.full_name, place: place(one.class_id) }));
  return (
    <Page
      title="People"
      intro={`Everyone who has an ID in this school. Only you can add one.${school.is_demo ? " Names and emails are invented." : ""}`}
    >
      <nav aria-label="IDs of the school" className="sheet mb-8 grid gap-px overflow-hidden bg-rule lg:grid-cols-3">
        <Use show="students" used={ids.student_used} of={ids.student_limit} word="student IDs used" note={`In ${counted(classes.length, "class", "classes")}`} />
        <Use show="staff" used={ids.staff_used} of={ids.staff_limit} word="staff IDs used" note="Teachers and school admins" />
        <Use show="parents" used={withParent} of={active.length} word="students have a parent" note={`${counted(count.parents, "parent")}, without a limit`} />
      </nav>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-rule">
        <Tabs
          label="Kind of people"
          tabs={(Object.keys(SHOW) as Show[]).map((key) => ({
            href: `/people?show=${key}`,
            name: `${SHOW[key]} ${count[key]}`,
            chosen: key === show,
          }))}
        />
        <div className="flex flex-wrap gap-3 pb-3">
          <Link href={`/people/import?kind=${show === "staff" ? "teacher" : show === "parents" ? "parent" : "student"}`} className="button-quiet">Add many from a file</Link>
          <AddPerson school={school.name} kind={show === "staff" ? "teacher" : show === "parents" ? "parent" : "student"} classes={rooms} students={children} />
        </div>
      </div>
      <PeopleList
        key={show}
        school={school.name}
        caption={SHOW[show]}
        head={head}
        numbers={numbers}
        people={people()}
        classes={rooms}
        students={children}
        levels={show === "staff"}
      />
    </Page>
  );
}
