import type { Metadata } from "next";
import Link from "next/link";
import { Count, Ring } from "@/components/charts";
import { BellLine, Child, Paper, People } from "@/components/icons";
import { Page, Register } from "@/components/page";
import { SchoolDrawing } from "@/components/school-drawing";
import { Tile } from "@/components/tile";
import { longDate, shortDate } from "@/lib/dates";
import { className, counted, readers } from "@/lib/school";
import { get, getSchool, only } from "@/lib/server";
import type { Bell, ClassRow, FullNotice, IndexStatus, Mark, Person, SetupCounts, Student } from "@/lib/types";

export const metadata: Metadata = { title: "Overview" };

const KINDS = [
  { key: "present", name: "Present", ring: "stroke-leaf", box: "bg-leaf" },
  { key: "late", name: "Late", ring: "stroke-marigold", box: "bg-marigold" },
  { key: "absent", name: "Absent", ring: "stroke-ink/45", box: "bg-ink/45" },
] as const;

export default async function Overview() {
  await only("admin");
  const [school, classes, students, users, notices, index, bell, setup] = await Promise.all([
    getSchool(),
    get<ClassRow[]>("/classes"),
    get<Student[]>("/students"),
    get<Person[]>("/users"),
    get<FullNotice[]>("/notices"),
    get<IndexStatus[]>("/notices/index"),
    get<Bell>("/early-bell"),
    get<SetupCounts>("/setup"),
  ]);
  const day = bell.last_school_day;
  const marks = await Promise.all(
    classes.map((one) => (day ? get<Mark[]>(`/classes/${one.id}/attendance?day=${day}`) : [])),
  );
  const people = (role: string) => users.filter((user) => user.role === role && user.is_active).length;
  const ready = setup.classes && setup.subjects && setup.teachers && setup.students && setup.lessons;
  const searchable = index.filter((one) => one.parts > 0 && one.replaced_by === null).length;
  const number = (of: Mark[], status: Mark["status"]) => of.filter((mark) => mark.status === status).length;
  const all = marks.flat();
  const came = all.length - number(all, "absent");
  return (
    <Page
      title={school.name}
      top={longDate(new Date())}
      intro={`${school.city}. ${counted(classes.length, "class", "classes")}, one page.`}
      art={<SchoolDrawing view="40 -10 680 462" className="h-48 w-80 [mask-image:linear-gradient(90deg,transparent,#000_25%,#000_75%,transparent)]" />}
    >
      <div className="space-y-10">
        {!ready && (
          <section aria-labelledby="start" className="sheet flex flex-wrap items-center justify-between gap-5 border-marigold p-5 sm:p-7">
            <div>
              <h2 id="start" className="text-2xl">Your school is not ready yet</h2>
              <p className="mt-1 leading-7 text-soft">Five steps, from the first class to the timetable.</p>
            </div>
            <Link href="/setup" className="button">Open the setup guide</Link>
          </section>
        )}
        <section aria-labelledby="in-school" className="sheet grid gap-px overflow-hidden bg-rule lg:grid-cols-[22rem_minmax(0,1fr)]">
          <div className="bg-sheet p-5 sm:p-7">
            <h2 id="in-school" className="text-2xl">{day ? "Who was in school" : "No attendance yet"}</h2>
            {all.length > 0 && day ? (
              <>
                <p className="mt-1 text-soft">{longDate(day)}, the last day marked</p>
                <div className="mt-6 flex flex-wrap items-center gap-x-7 gap-y-5">
                  <Ring parts={KINDS.map(({ key, ring }) => ({ value: number(all, key), look: ring }))}>
                    <span className="block text-4xl font-semibold"><Count value={came} /></span>
                    <span className="text-xs text-soft">of {all.length} came</span>
                  </Ring>
                  <ul className="space-y-2">
                    {KINDS.map(({ key, name, box }) => (
                      <li key={key} className="grid grid-cols-[1rem_4rem_auto] items-center gap-2">
                        <span aria-hidden="true" className={`size-3 rounded-xs ${box}`} />
                        {name}
                        <span className="font-mono">{number(all, key)}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </>
            ) : (
              <p className="mt-2 leading-7 text-soft">The ring fills when a teacher marks the first day.</p>
            )}
          </div>
          <div className="min-w-0 bg-sheet px-5 py-4 sm:px-7">
            <Register
              caption="Attendance and flags of each class"
              head={["Class", "Students", "Attendance", "Flagged"]}
              empty="No classes have been entered yet."
              lines={classes.map((one, at) => {
                const name = className(one);
                const own = marks[at] ?? [];
                const words = own.length
                  ? KINDS.map(({ key, name }) => `${number(own, key)} ${name.toLowerCase()}`).join(", ")
                  : "Not marked";
                return {
                  key: one.id,
                  cells: [
                    { text: name, node: <Link href={`/classes?class=${name}`} className="link">{name}</Link> },
                    { text: String(students.filter((student) => student.class_id === one.id).length), mono: true },
                    {
                      text: words,
                      node: (
                        <span className="block min-w-44">
                          {own.length > 0 && (
                            <span aria-hidden="true" className="mb-1.5 flex h-2.5 origin-left animate-widen gap-0.5 overflow-hidden rounded-full">
                              {KINDS.map(({ key, box }) => <span key={key} className={box} style={{ width: `${(number(own, key) / own.length) * 100}%` }} />)}
                            </span>
                          )}
                          <span className="text-sm">{words}</span>
                        </span>
                      ),
                    },
                    { text: String(bell.students.filter((student) => student.class_name === name).length), mono: true },
                  ],
                };
              })}
            />
            <p className="py-3 text-sm text-soft">Flags are a model’s estimate from demo data, not a verdict.</p>
          </div>
        </section>

        <nav aria-label="The school in numbers" className="sheet grid gap-px overflow-hidden bg-rule sm:grid-cols-2 lg:grid-cols-4">
          <Tile href="/people" Mark={Child} name="Students" note={`In ${counted(classes.length, "class", "classes")}`}><Count value={students.length} /></Tile>
          <Tile href="/people?show=staff" Mark={People} name="Teachers" note={`And ${counted(people("parent"), "parent")}`}><Count value={people("teacher")} /></Tile>
          <Tile href="/early-bell" Mark={BellLine} name="Flagged" note={`Of ${bell.students_scored} students scored`}><Count value={bell.students.length} /></Tile>
          <Tile href="/notices" Mark={Paper} name="Notices" note={`The assistant answers from ${searchable}`}><Count value={notices.length} /></Tile>
        </nav>

        <section aria-labelledby="latest">
          <div className="flex flex-wrap items-baseline justify-between gap-4">
            <h2 id="latest" className="text-3xl">Latest on the board</h2>
            <Link href="/notices" className="link inline-flex min-h-11 items-center">Open the notice board</Link>
          </div>
          {notices.length === 0 && <p className="mt-3 text-soft">No notices yet.</p>}
          <ul className="felt mt-3 grid gap-5 rounded-lg p-5 empty:hidden sm:grid-cols-3 sm:p-7">
            {notices.slice(0, 3).map((notice) => (
              <li key={notice.id} className="sheet relative rounded-sm p-5 pt-9 odd:-rotate-[0.6deg]">
                <span aria-hidden="true" className="absolute top-3 left-1/2 size-4 -translate-x-1/2 rounded-full bg-marigold shadow-md ring-1 ring-navy/40" />
                <p className="font-mono text-xs text-soft">{shortDate(notice.published_on)}</p>
                <h3 className="mt-1 text-xl">{notice.title}</h3>
                <p className="mt-3 text-sm text-soft">{readers(notice.audience, notice.class_id ? className(classes.find((one) => one.id === notice.class_id)!) : undefined)}</p>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </Page>
  );
}
