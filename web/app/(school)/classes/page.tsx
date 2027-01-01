import type { Metadata } from "next";
import { Page, Register, Tabs } from "@/components/page";
import { Timetable } from "@/components/timetable";
import { longDate } from "@/lib/dates";
import { className, counted } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { Assignment, ClassRow, Mark, Person, Slot, Student, Subject } from "@/lib/types";

export const metadata: Metadata = { title: "Classes" };

const STATUS = { present: "Present", late: "Late", absent: "Absent" };

export default async function Classes({ searchParams }: PageProps<"/classes">) {
  await only("admin");
  const [classes, { class: wanted }] = await Promise.all([get<ClassRow[]>("/classes"), searchParams]);
  const chosen = classes.find((one) => className(one) === wanted) ?? classes[0];
  if (!chosen) return <Page title="Classes" intro="No classes have been entered yet.">{null}</Page>;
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
  return (
    <Page title="Classes" intro="Students, subject teachers and the week of each class.">
      <Tabs
        label="Class"
        tabs={classes.map((one) => ({
          href: `/classes?class=${className(one)}`,
          name: className(one),
          chosen: one.id === chosen.id,
        }))}
      />
      <h2 className="mt-10 text-2xl">Week of {name}</h2>
      <div className="mt-3">
        <Timetable slots={slots} name={name} />
      </div>
      <h2 className="mt-14 text-2xl">Subject teachers</h2>
      <dl className="mt-3 grid gap-x-10 border-t border-rule sm:grid-cols-2">
        {assignments
          .filter((one) => one.class_id === chosen.id)
          .map((one) => (
            <div key={one.subject_id} className="flex justify-between gap-4 border-b border-rule py-3">
              <dt className="text-soft">{subjects.find((subject) => subject.id === one.subject_id)?.name}</dt>
              <dd className="font-medium">{teachers.find((teacher) => teacher.id === one.teacher_id)?.full_name}</dd>
            </div>
          ))}
      </dl>
      <h2 className="mt-14 text-2xl">{counted(students.length, "student")}</h2>
      <p className="mt-2 mb-3 text-soft">
        {day ? `Attendance is from ${longDate(day)}, the last day marked.` : "No attendance has been marked yet."}
      </p>
      <Register
        caption={`Students of ${name}`}
        numbers="Roll"
        head={["Name", "Admission number", "Attendance"]}
        empty="No students have been entered yet."
        lines={students.map((one) => {
          const mark = status.get(one.id);
          return {
            key: one.id,
            number: one.roll_no,
            cells: [
              { text: one.full_name },
              { text: one.admission_no, mono: true },
              {
                text: mark ? STATUS[mark] : "Not marked",
                look: mark === "present" ? "text-soft" : "font-medium underline decoration-marigold decoration-2 underline-offset-4",
              },
            ],
          };
        })}
      />
    </Page>
  );
}
