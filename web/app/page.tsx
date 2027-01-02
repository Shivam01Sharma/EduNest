import Link from "next/link";
import saved from "@/content/samples.json";
import { Count } from "@/components/charts";
import { DemoDoors } from "@/components/demo-doors";
import { Arrow, Check, Halt } from "@/components/icons";
import { Reveal } from "@/components/motion";
import { PublicFooter, PublicHeader, Section } from "@/components/public";
import { Sample, type SavedSample } from "@/components/sample";
import { SchoolDay } from "@/components/school-day";
import { SchoolDrawing } from "@/components/school-drawing";
import { StillButton } from "@/components/still-button";
import { Tagline } from "@/components/tagline";
import { ThreeRoutes } from "@/components/three-routes";
import { shortDate } from "@/lib/dates";
import { type Login, LOGINS } from "@/lib/roles";

const STORY = [
  "A parent asks a question.",
  "EduNest reads the school’s own notices and records.",
  "The answer comes home, with its source.",
  "And the Early Bell tells teachers whom to check on.",
];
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

export default function Landing() {
  const day = shortDate(saved.source.run_started);
  const samples = saved.samples as unknown as SavedSample[];
  const { right, of } = saved.test;
  return (
    <>
      <PublicHeader />
      <main id="main">
        <div className="school-sky day-starts relative overflow-hidden">
          <div className="mx-auto max-w-[90rem]">
            <div className="relative z-10 px-5 pt-10 text-center sm:px-8 lg:pt-12">
              <h1 className="text-[2.75rem] leading-[1.05] tracking-tight text-balance text-(--d-text) sm:text-[4.25rem] lg:text-[5rem]">
                <Tagline lines />
              </h1>
              {/* What the birds are doing in the picture, and what EduNest does (globals.css, "The story"). */}
              <ol className="says mt-9 font-serif text-xl leading-8 text-balance text-(--d-text) sm:mt-11 sm:text-2xl">
                {STORY.map((line, at) => <li key={line} style={{ "--i": at } as React.CSSProperties}>{line}</li>)}
              </ol>
              <p className="mt-6 flex animate-arrive flex-wrap justify-center gap-3 [--wait:200ms]">
                <a href="#sign-in" className="button min-h-12 px-6">
                  Open the demo school
                  <Arrow className="size-5" />
                </a>
                <a href="#answers" className="button-quiet min-h-12 bg-sheet px-5 text-base">See how it answers</a>
              </p>
            </div>
            <SchoolDrawing birds view="-110 -10 980 470" className="mt-3 h-[17rem] w-full overflow-visible sm:h-[24rem] lg:h-[25rem]" />
          </div>
          <StillButton className="right-4 bottom-4" />
        </div>

        <Section name="A real answer" id="answers">
          <div className="grid items-start gap-x-14 gap-y-8 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.9fr)]">
            <p className="max-w-xl text-lg leading-8">
              EduNest answers parents and teachers from the school’s own notices and records. Choose a question,
              then press the stamp to read the sentence behind the answer.
            </p>
            <Sample samples={samples} saved={day} />
          </div>
        </Section>

        <Section name="How it answers" tone="sky">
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

        <Section name="Who sees what" tone="mint">
          <Reveal>
            <div className="space-y-5 sm:hidden">
              {ROLES.map((role, at) => (
                <section key={role} data-login={role} className="sheet overflow-hidden">
                  <h3 className="bg-accent-wash px-4 py-2.5 text-xl text-accent">{LOGINS[role]}</h3>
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
                      <th key={role} scope="col" data-login={role} className="bg-accent-wash px-5 py-3.5 font-serif text-xl font-medium text-accent">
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

        <Section name="A day at EduNest">
          <SchoolDay />
        </Section>

        <Section name="Open the demo" tone="peach" id="sign-in">
          <p className="mb-8 max-w-3xl text-lg leading-8">
            Walk into Neem Valley Demo School. Each login has its own colour, so you always know whose
            register you have open. No password needed.
          </p>
          <DemoDoors />
        </Section>
      </main>
      <PublicFooter />
    </>
  );
}
