import type { Metadata } from "next";
import Link from "next/link";
import { Progress } from "@/components/charts";
import { Empty } from "@/components/empty";
import { Page, Tabs } from "@/components/page";
import { SubstituteDesk } from "@/components/substitute-desk";
import { TimetableDesk } from "@/components/timetable-desk";
import { className, counted, DAYS, today, weekdayOf } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { Assignment, ClassRow, Lesson, Person, Settings, Subject, Substitution } from "@/lib/types";

export const metadata: Metadata = { title: "Timetable" };

const VIEWS = { week: "Lessons", teachers: "Teachers’ week", substitutes: "Substitutes" } as const;
type View = keyof typeof VIEWS;

/** Today, or the next day with lessons. */
function nextSchoolDay(weekDays: number): string {
  const day = new Date(`${today()}T00:00:00Z`);
  while ((day.getUTCDay() || 7) > weekDays) day.setUTCDate(day.getUTCDate() + 1);
  return day.toISOString().slice(0, 10);
}

export default async function TimetablePage({ searchParams }: PageProps<"/timetable">) {
  await only("admin");
  const asked = await searchParams;
  const settings = await get<Settings>("/school/settings");
  const view: View = typeof asked.view === "string" && asked.view in VIEWS ? (asked.view as View) : "week";
  const day = typeof asked.day === "string" && /^\d{4}-\d{2}-\d{2}$/.test(asked.day) && asked.day >= today() && !Number.isNaN(Date.parse(asked.day)) ? asked.day : nextSchoolDay(settings.week_days);
  const [classes, subjects, people, assignments, lessons, substitutions] = await Promise.all([
    get<ClassRow[]>("/classes"),
    get<Subject[]>("/subjects"),
    get<Person[]>("/users?role=teacher"),
    get<Assignment[]>("/teacher-assignments"),
    get<Lesson[]>("/timetable"),
    view === "substitutes" ? get<Substitution[]>(`/substitutions?day=${day}`) : [],
  ]);
  const teachers = people.map((one) => ({ id: one.id, name: one.full_name, active: one.is_active }));
  const places = classes.map((one) => ({ id: one.id, name: className(one) }));
  const chosen = places.find((one) => one.name === asked.class) ?? places[0];
  const tabs = (
    <Tabs
      label="Parts of the timetable"
      tabs={(Object.keys(VIEWS) as View[]).map((key) => ({ href: `/timetable?view=${key}`, name: VIEWS[key], chosen: key === view }))}
    />
  );
  const missing = classes.length === 0 ? "classes" : subjects.length === 0 ? "subjects" : settings.periods.length === 0 ? "periods" : null;
  if (missing) {
    return (
      <Page title="Timetable" tabs={tabs}>
        <Empty art="register" title={missing === "periods" ? "The school day has no periods yet" : `No ${missing} yet`}>
          {missing === "periods" ? "Say when each period starts and ends. Then lessons can be placed." : "The timetable comes after classes, subjects and teachers."}{" "}
          <Link href={missing === "periods" ? "/settings" : "/setup"} className="link">{missing === "periods" ? "Open Settings" : "Open the setup guide"}</Link>
        </Empty>
      </Page>
    );
  }
  if (view === "teachers") {
    const possible = settings.periods.length * settings.week_days;
    const loads = teachers
      .filter((one) => one.active)
      .map((one) => ({ ...one, own: lessons.filter((each) => each.teacher_id === one.id) }))
      .sort((a, b) => b.own.length - a.own.length || a.name.localeCompare(b.name));
    return (
      <Page title="Timetable" intro={`How many of the ${possible} periods of a week each teacher teaches.`} tabs={tabs}>
        {loads.length === 0 ? (
          <Empty art="register" title="No teachers yet"><Link href="/people?show=staff" className="link">Add teachers on the page People</Link></Empty>
        ) : (
          <ul className="sheet px-4 sm:px-6">
            {loads.map(({ id, name, own }, at) => (
              <li key={id} className="grid items-center gap-x-6 gap-y-2 border-b border-rule py-3.5 last:border-0 sm:grid-cols-[14rem_minmax(0,1fr)_15rem]">
                <span className="font-medium">{name}</span>
                <Progress percent={(own.length / possible) * 100} order={at} />
                <span className="text-sm leading-6">
                  {own.length ? counted(own.length, "lesson") : "No lessons"}
                  <span className="block text-soft">
                    {own.length > 0 && DAYS.slice(0, settings.week_days).map((name, index) => `${name.slice(0, 3)} ${own.filter((each) => each.weekday === index + 1).length}`).join(", ")}
                  </span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </Page>
    );
  }
  if (view === "substitutes") {
    return (
      <Page title="Timetable" intro="A teacher is away for a day? Choose who takes each lesson. The class opens for the substitute on that day only." tabs={tabs}>
        <SubstituteDesk
          key={day}
          day={day}
          first={today()}
          lessons={lessons.filter((one) => one.weekday === weekdayOf(day))}
          substitutions={substitutions}
          classes={places}
          subjects={subjects}
          teachers={teachers}
          periods={settings.periods}
        />
      </Page>
    );
  }
  return (
    <Page title="Timetable" intro="Choose a subject, then press a period that says “free”. You can drag the subject there too." tabs={tabs}>
      <nav aria-label="Class" className="mb-6 flex flex-wrap gap-2">
        {places.map((one) => (
          <Link
            key={one.id}
            href={`/timetable?class=${one.name}`}
            scroll={false}
            aria-current={one.id === chosen!.id ? "true" : undefined}
            className="grid min-h-11 min-w-14 place-items-center rounded-md border border-edge bg-sheet px-3 font-mono transition-colors hover:bg-accent-wash aria-[current=true]:border-accent aria-[current=true]:bg-accent aria-[current=true]:text-sheet"
          >
            {one.name}
          </Link>
        ))}
      </nav>
      <TimetableDesk
        key={chosen!.id}
        place={chosen!}
        classes={places}
        subjects={subjects}
        teachers={teachers}
        own={assignments.filter((one) => one.class_id === chosen!.id)}
        lessons={lessons}
        settings={settings}
      />
    </Page>
  );
}
