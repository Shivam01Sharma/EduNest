import type { Metadata } from "next";
import Link from "next/link";
import { Empty } from "@/components/empty";
import { Calendar, Gear, Paper, People } from "@/components/icons";
import { Page, Tabs } from "@/components/page";
import { longDate } from "@/lib/dates";
import { today } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { Change, Person as User } from "@/lib/types";

export const metadata: Metadata = { title: "History" };

const KINDS = { all: "Everything", people: "People", classes: "Classes", timetable: "Timetable", settings: "Settings" } as const;
const MARKS: Record<string, typeof Paper> = { people: People, classes: Paper, timetable: Calendar, settings: Gear };
const PART = 60;
const time = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata" });

/** Who changed what and when, newest first. Passwords never reach this list. */
export default async function History({ searchParams }: PageProps<"/history">) {
  await only("admin");
  const asked = await searchParams;
  const text = (name: string, shape: RegExp) => (typeof asked[name] === "string" && shape.test(asked[name]) ? asked[name] : "");
  const chosen = { kind: text("kind", /^(people|classes|timetable|settings)$/), by: text("by", /^\d{1,9}$/), day: text("day", /^\d{4}-\d{2}-\d{2}$/), before: text("before", /^\d{1,9}$/) };
  const address = (change: Partial<typeof chosen>) => {
    const query = new URLSearchParams(Object.entries({ ...chosen, before: "", ...change }).filter(([, value]) => value));
    return query.size ? `?${query}` : "";
  };
  const [changes, admins] = await Promise.all([get<Change[]>(`/history${address({ before: chosen.before })}`), get<User[]>("/users?role=admin")]);
  const days = Map.groupBy(changes, (one) => today(new Date(one.at)));
  const filtered = chosen.kind || chosen.by || chosen.day;
  return (
    <Page
      title="History"
      intro="Who changed what, and when. Nobody can edit this list, and it holds no passwords."
      tabs={<Tabs label="Kind of change" tabs={Object.entries(KINDS).map(([key, name]) => ({ href: `/history${address({ kind: key === "all" ? "" : key })}`, name, chosen: (chosen.kind || "all") === key }))} />}
    >
      <form action="/history" className="mb-8 flex flex-wrap items-end gap-4">
        {chosen.kind && <input type="hidden" name="kind" value={chosen.kind} />}
        <label className="min-w-48 text-sm font-medium">
          Changed by
          <select name="by" key={chosen.by} defaultValue={chosen.by} className="field mt-1.5 font-normal"><option value="">Anyone</option>{admins.map((one) => <option key={one.id} value={one.id}>{one.full_name}</option>)}</select>
        </label>
        <label className="text-sm font-medium">Day<input type="date" name="day" key={chosen.day} defaultValue={chosen.day} max={today()} className="field mt-1.5 font-normal" /></label>
        <button className="button-quiet">Show</button>
        {filtered && <Link href="/history" className="link inline-flex min-h-11 items-center">Show everything</Link>}
      </form>
      {changes.length === 0 ? (
        <Empty art="register" title={filtered ? "No change matches" : "Nothing has changed yet"}>
          {filtered ? "Try another day or another kind." : "When an admin adds a person or moves a lesson, it is written here."}
        </Empty>
      ) : (
        <div className="space-y-10">
          {[...days].map(([day, own]) => (
            <section key={day} aria-labelledby={`d${day}`}>
              <h2 id={`d${day}`} className="text-2xl">{day === today() ? "Today" : longDate(day)}</h2>
              <ol className="mt-4 ml-5 border-l-2 border-margin">
                {own.map((one, at) => {
                  const Mark = MARKS[one.kind] ?? Paper;
                  return (
                    <li key={one.id} style={{ "--i": at } as React.CSSProperties} className="relative animate-arrive pb-5 pl-9">
                      <span aria-hidden="true" className="absolute top-0 -left-[1.1875rem] grid size-9 place-items-center rounded-full border border-rule bg-sheet text-accent"><Mark className="size-4.5" /></span>
                      <p className="leading-7 font-medium break-words">{one.what}</p>
                      <p className="text-sm leading-6 text-soft"><time dateTime={one.at} className="font-mono">{time.format(new Date(one.at))}</time>, {one.who}</p>
                    </li>
                  );
                })}
              </ol>
            </section>
          ))}
          {changes.length === PART && <Link href={`/history${address({ before: String(changes.at(-1)!.id) })}`} className="button-quiet w-fit">Show older changes</Link>}
        </div>
      )}
    </Page>
  );
}
