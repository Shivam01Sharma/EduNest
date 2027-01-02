import Link from "next/link";
import saved from "@/content/samples.json";
import { Count } from "@/components/charts";
import { DemoDoors, type Door } from "@/components/demo-doors";
import { Arrow, Check, Halt } from "@/components/icons";
import { Reveal } from "@/components/motion";
import { PublicFooter, PublicHeader, Section } from "@/components/public";
import { Sample, type SavedSample } from "@/components/sample";
import { ThreeRoutes } from "@/components/three-routes";
import { shortDate } from "@/lib/dates";
import { type Login, LOGINS } from "@/lib/roles";

/** The logins that work today. A new one needs its line here and its account in `enterDemo`. */
const OPEN: Omit<Door, "name">[] = [
  { login: "teacher", person: "Classes 9‑A and 9‑B", sees: "The Early Bell list of students to check on, and the assistant." },
  { login: "parent", person: "Two children, 9‑A and 10‑B", sees: "Attendance, results, timetable and notices for both children." },
  { login: "admin", person: "The whole school", sees: "People, classes, notices and Early Bell for every class." },
];
const DOORS: Door[] = OPEN.map((door) => ({ ...door, name: LOGINS[door.login] }));

const ROLES: Login[] = ["admin", "teacher", "parent"];
const SEES = [
  ["School notices", "All of them", "For everyone or for teachers", "For everyone or for parents"],
  ["Attendance, results, timetable", "Whole school", "Own classes", "Own children"],
  ["Risk signals", "Whole school", "Own classes", "Never shown"],
] as const;

function Seen({ text }: { text: string }) {
  const never = text === "Never shown";
  return (
    <span className={`flex gap-2 ${never ? "font-medium" : ""}`}>
      {never ? <Halt className="mt-1 size-4 text-brick" /> : <Check className="mt-1 size-4 text-leaf" />}
      {text}
    </span>
  );
}

export default async function Landing({ searchParams }: PageProps<"/">) {
  const { ended } = await searchParams;
  const day = shortDate(saved.source.run_started);
  const samples = saved.samples as unknown as SavedSample[];
  const { right, of } = saved.test;
  return (
    <>
      <PublicHeader />
      <main id="main">
        {/* The cover of the register: navy cloth, ruled lines and the red margin. */}
        <div className="bg-cover text-on-panel [--rule:rgb(250_248_243/0.16)]">
          <div className="mx-auto grid max-w-[90rem] lg:grid-cols-[13rem_1fr]">
            <p className="hidden px-8 pt-20 font-mono text-xs leading-6 lg:block">
              Demo register
              <br />
              2026-27
            </p>
            <div className="grid items-start gap-x-14 gap-y-12 px-5 py-12 sm:px-8 lg:border-l-2 lg:border-margin lg:py-16 lg:pl-12 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
              <div>
                <h1 className="ruled text-[2.6rem] leading-[3rem] [--line:3rem] sm:text-[4rem] sm:leading-[4.5rem] sm:[--line:4.5rem]">
                  <span className="block animate-arrive">Ask the school. </span>
                  <span className="block animate-arrive [--wait:100ms]">
                    See <span className="marker">the line it came from.</span>
                  </span>
                </h1>
                <div className="animate-arrive pt-8 [--wait:200ms]">
                  <p className="max-w-[34rem] text-lg leading-8">
                    EduNest answers parents and teachers from the school’s own notices and records. Each
                    morning it also shows teachers which students to check on, and why.
                  </p>
                  <a href="#sign-in" className="button mt-8 min-h-12 px-6 ring-1 ring-on-panel/35">
                    Open the demo school
                    <Arrow className="size-5" />
                  </a>
                </div>
              </div>
              <Sample samples={samples} saved={day} />
            </div>
          </div>
        </div>

        <div className="mx-auto max-w-[90rem]">
          <Section name="How it answers">
            <p className="mb-12 max-w-3xl text-lg leading-8">
              A question takes one of three routes, or two together. The ribbon above each answer shows
              which ones were used. These are saved answers from the test.
            </p>
            <ThreeRoutes samples={samples} />
          </Section>

          <Section name="How often it is right">
            <Reveal className="grid items-center gap-x-14 gap-y-8 lg:grid-cols-[auto_minmax(0,1fr)]">
              <div>
                <p className="text-6xl font-semibold tracking-tight">
                  <Count value={right} /> <span className="text-3xl font-normal tracking-normal text-soft">of {of}</span>
                </p>
                {/* One box for each test case, so the failures are as easy to see as the rest. */}
                <div aria-hidden="true" className="mt-5 grid w-fit grid-cols-[repeat(12,1.25rem)] gap-1">
                  {Array.from({ length: of }, (_, at) => (
                    <span
                      key={at}
                      style={{ animationDelay: `${at * 8}ms` }}
                      className={`grid size-5 animate-settle place-items-center rounded-xs ${at < right ? "bg-leaf text-paper" : "border border-edge"}`}
                    >
                      {at < right && <Check className="size-3.5" />}
                    </span>
                  ))}
                </div>
              </div>
              <div className="max-w-xl space-y-5 text-lg leading-8">
                <p>
                  In its one final test the assistant got {right} of {of} cases right. The empty boxes are
                  the {of - right} it got wrong.
                </p>
                <p>
                  The samples above were picked from that test to show each route.{" "}
                  <Link href="/proof" className="link">See every result and every failure</Link>
                </p>
              </div>
            </Reveal>
          </Section>

          <Section name="Who sees what">
            <Reveal>
              <div className="space-y-5 sm:hidden">
                {ROLES.map((role, at) => (
                  <section key={role} data-login={role} className="sheet overflow-hidden">
                    <h3 className="bg-spine px-4 py-2.5 text-xl text-on-panel">{LOGINS[role]}</h3>
                    <dl className="px-4">
                      {SEES.map(([what, ...who]) => (
                        <div key={what} className="border-b border-rule py-3 last:border-0">
                          <dt className="text-sm text-soft">{what}</dt>
                          <dd className="mt-1"><Seen text={who[at]!} /></dd>
                        </div>
                      ))}
                    </dl>
                  </section>
                ))}
              </div>
              <div className="sheet hidden overflow-hidden sm:block">
                <table className="w-full table-fixed text-left">
                  <caption className="sr-only">What each login can see</caption>
                  <thead>
                    <tr>
                      <td />
                      {ROLES.map((role) => (
                        <th key={role} scope="col" data-login={role} className="bg-spine px-5 py-3.5 font-serif text-xl font-medium text-on-panel">
                          {LOGINS[role]}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {SEES.map(([what, ...who]) => (
                      <tr key={what} className="border-t border-rule align-top">
                        <th scope="row" className="px-5 py-4 font-medium">{what}</th>
                        {who.map((text, at) => (
                          <td key={at} className="px-5 py-4"><Seen text={text} /></td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Reveal>
            <p className="mt-6 max-w-3xl leading-7">
              The server and the database enforce these limits, not the wording given to the AI model. Each
              school’s data is separate.{" "}
              <Link href="/wall" className="link">Try to cross from one school to the other</Link>
            </p>
          </Section>

          <Section name="Open the demo" id="sign-in">
            {ended && (
              <p role="alert" className="mb-6 rounded-md border border-marigold bg-wash px-4 py-3">
                Your session has ended. Choose an account to come back in.
              </p>
            )}
            <p className="mb-8 max-w-3xl text-lg leading-8">
              Walk into Neem Valley Demo School. Each login has its own colour, so you always know whose
              register you have open. No password needed.
            </p>
            <DemoDoors doors={DOORS} />
          </Section>
        </div>
      </main>
      <PublicFooter />
    </>
  );
}
