import saved from "@/content/samples.json";
import { DemoDoors } from "@/components/demo-doors";
import { Arrow } from "@/components/icons";
import { Sample, type SavedSample } from "@/components/sample";
import { ThemeButton } from "@/components/theme-button";
import { Wordmark } from "@/components/wordmark";
import { shortDate } from "@/lib/dates";

const ROLES = ["School admin", "Teacher", "Parent"];
const SEES = [
  ["School notices", "All of them", "For everyone or for teachers", "For everyone or for parents"],
  ["Attendance, results, timetable", "Whole school", "Own classes", "Own children"],
  ["Risk signals", "Whole school", "Own classes", "Never shown"],
] as const;

/** A part of the page: its name is written in the margin, left of the red line. */
function Section({ name, id, children }: { name: string; id?: string; children: React.ReactNode }) {
  return (
    <section id={id} className="grid grid-cols-[minmax(0,1fr)] lg:grid-cols-[13rem_1fr]">
      <h2 className="px-5 pt-14 text-2xl sm:px-8 lg:pt-20 lg:pr-6">{name}</h2>
      <div className="min-w-0 px-5 pt-6 pb-4 sm:px-8 lg:border-l-2 lg:border-margin lg:pt-20 lg:pl-12">{children}</div>
    </section>
  );
}

export default async function Landing({ searchParams }: PageProps<"/">) {
  const { ended } = await searchParams;
  const day = shortDate(saved.source.run_started);
  return (
    <div className="mx-auto max-w-[90rem]">
      <header className="flex items-center justify-between px-5 py-3 sm:px-8">
        <Wordmark />
        <nav aria-label="Main" className="flex items-center gap-2">
          <ThemeButton className="hover:bg-wash" />
          <a href="#sign-in" className="flex min-h-11 items-center px-2 font-medium underline decoration-marigold decoration-2 underline-offset-4">
            Open the demo
          </a>
        </nav>
      </header>
      <main id="main">
        <div className="grid border-y border-rule lg:grid-cols-[13rem_1fr]">
          <p className="hidden px-8 pt-20 font-mono text-xs leading-6 text-soft lg:block">
            Demo register
            <br />
            2026-27
          </p>
          <div className="grid gap-x-12 gap-y-10 px-5 py-10 sm:px-8 lg:border-l-2 lg:border-margin lg:py-14 lg:pl-12 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
            <div>
              <h1 className="ruled [--line:3rem] sm:[--line:4.5rem] text-[2.6rem] leading-[3rem] sm:text-[4rem] sm:leading-[4.5rem]">
                Ask the school. See the line it came from.
              </h1>
              <div className="pt-8">
                <p className="max-w-[34rem] text-lg leading-8">
                  EduNest answers parents and teachers from the school’s own notices and records. Each
                  morning it also shows teachers which students to check on, and why.
                </p>
                <a
                  href="#sign-in"
                  className="mt-8 inline-flex min-h-12 items-center gap-3 bg-panel px-6 font-medium text-on-panel ring-1 ring-edge transition-colors hover:bg-marigold hover:text-navy"
                >
                  Open the demo school
                  <Arrow className="size-5" />
                </a>
              </div>
            </div>
            <Sample samples={saved.samples as unknown as SavedSample[]} saved={day} />
          </div>
        </div>

        <Section name="How it answers">
          <div className="max-w-3xl space-y-6 text-lg leading-8">
            <p>
              A question takes one of three routes: <strong>Notices</strong>, <strong>Records</strong> or{" "}
              <strong>Risk</strong>. The ribbon above each answer shows which ones were used.
            </p>
            <p>
              An answer from a notice carries a stamp. Open it to read the notice with the supporting
              sentence marked. If no notice supports an answer, EduNest says it could not find one.
            </p>
            <p>
              In its one final test the assistant got {saved.test.right} of {saved.test.of} cases right.
              The samples above were picked from that test to show each route.
            </p>
          </div>
        </Section>

        <Section name="Who sees what">
          <dl className="border-t border-ink sm:hidden">
            {SEES.map(([what, ...who]) => (
              <div key={what} className="border-b border-rule py-4">
                <dt className="font-medium">{what}</dt>
                {who.map((text, at) => (
                  <dd key={at} className="mt-2 grid grid-cols-[7.5rem_1fr] text-soft">
                    <span>{ROLES[at]}</span>
                    <span className={text === "Never shown" ? "font-medium text-brick" : "text-ink"}>{text}</span>
                  </dd>
                ))}
              </div>
            ))}
          </dl>
          <div className="hidden sm:block">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-ink">
                  <td />
                  {ROLES.map((role) => (
                    <th key={role} scope="col" className="py-3 pr-6 font-serif text-xl font-medium">
                      {role}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {SEES.map(([what, ...who]) => (
                  <tr key={what} className="border-b border-rule">
                    <th scope="row" className="py-4 pr-6 font-medium">{what}</th>
                    {who.map((text, at) => (
                      <td key={at} className={`py-4 pr-6 ${text === "Never shown" ? "font-medium text-brick" : "text-soft"}`}>
                        {text}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-6 max-w-3xl leading-7 text-soft">
            The server and the database enforce these limits, not the wording given to the AI model. Each
            school’s data is separate.
          </p>
        </Section>

        <Section name="Open the demo" id="sign-in">
          {ended && (
            <p role="alert" className="mb-6 border-l-4 border-marigold bg-wash px-4 py-3">
              Your session has ended. Choose an account to come back in.
            </p>
          )}
          <p className="mb-8 max-w-3xl text-lg leading-8">
            Walk into Neem Valley Demo School as one of three people. No password needed.
          </p>
          <DemoDoors />
        </Section>
      </main>
      <footer className="mt-16 border-t border-rule px-5 py-8 text-sm leading-6 text-soft sm:px-8 lg:pl-[16rem]">
        <p className="max-w-3xl">
          All schools, people and notices here are invented. The risk model learned from UK university data
          and is not proven for Indian schools.
        </p>
      </footer>
    </div>
  );
}
