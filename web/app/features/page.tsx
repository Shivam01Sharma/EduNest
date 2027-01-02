import type { Metadata } from "next";
import Link from "next/link";
import saved from "@/content/samples.json";
import { Arrow, BellLine, Child, type Clock, Home } from "@/components/icons";
import { Reveal } from "@/components/motion";
import { Opening, PublicFooter, PublicHeader } from "@/components/public";
import { RecordCard } from "@/components/record-card";
import { RouteRibbon } from "@/components/route-ribbon";
import type { SavedSample } from "@/components/sample";
import { SidePanel } from "@/components/side-panel";
import { SourceStamp } from "@/components/source-stamp";
import { shortDate } from "@/lib/dates";
import { LOGINS } from "@/lib/roles";
import type { Notice, Role, Source } from "@/lib/types";

export const metadata: Metadata = {
  title: "Features",
  description: "What a teacher, a parent and the school office can do in EduNest today.",
};

/** A saved answer with everything that came with it. The ribbon, the stamp and the record all work. */
function SavedAnswer({ sample }: { sample: SavedSample }) {
  return (
    <div className="sheet p-5 text-ink sm:p-7">
      <p className="font-serif text-2xl leading-8">{sample.question}</p>
      <div className="mt-5"><RouteRibbon routes={sample.routes} role={sample.asker} /></div>
      <p className="mt-5 text-lg leading-8">{sample.answer}</p>
      {sample.sources.length > 0 && (
        <div className="mt-5 flex flex-wrap gap-4">
          {sample.sources.map((source) => (
            <SourceStamp key={source.start} source={source} notice={sample.notices.find((one) => one.id === source.notice_id)} />
          ))}
        </div>
      )}
      <div className="mt-6">{sample.tools.map((use, at) => <RecordCard key={at} use={use} open />)}</div>
    </div>
  );
}

function PinnedNotice({ notice, source }: { notice: Notice; source: Source }) {
  return (
    <div className="felt rounded-lg border border-rule px-6 py-10 sm:px-12">
      <SidePanel
        name={notice.title}
        look="sheet relative block w-full -rotate-1 p-6 pt-9 text-left text-ink transition-[rotate,translate] duration-150 hover:-translate-y-1 hover:rotate-0"
        open={
          <>
            <span aria-hidden="true" className="absolute top-3 left-1/2 size-4 -translate-x-1/2 rounded-full bg-marigold shadow-md ring-1 ring-navy/30" />
            <span className="font-mono text-xs text-soft">{shortDate(source.published_on)}</span>
            <span className="mt-1 block font-serif text-3xl">{notice.title}</span>
            <span className="mt-3 line-clamp-2 block leading-7">{notice.body}</span>
            <span className="link mt-4 inline-block">Read the notice</span>
          </>
        }
      >
        <p className="font-mono text-sm text-soft">Published {shortDate(source.published_on)}</p>
        <h3 className="mt-1 pr-12 text-3xl">{notice.title}</h3>
        <p className="mt-5 text-lg leading-8">{notice.body}</p>
      </SidePanel>
    </div>
  );
}

function Login({ role, Mark, say, more, children }: { role: Role; Mark: typeof Clock; say: string; more: string[]; children: React.ReactNode }) {
  return (
    <section id={role} data-login={role} aria-labelledby={`${role}-name`} className="border-b border-rule bg-accent-wash">
      <div className="mx-auto grid max-w-[90rem] items-center gap-x-16 gap-y-10 px-5 py-14 sm:px-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)] lg:py-24 lg:pl-16">
        <div>
          <span className="grid size-14 place-items-center rounded-full bg-spine text-on-panel"><Mark className="size-7" /></span>
          <h2 id={`${role}-name`} className="mt-5 text-4xl text-accent sm:text-5xl">{LOGINS[role]}</h2>
          <p className="mt-4 max-w-lg text-xl leading-8">{say}</p>
          <ul className="mt-6 max-w-lg border-t border-edge/50">
            {more.map((one) => <li key={one} className="border-b border-edge/50 py-3">{one}</li>)}
          </ul>
        </div>
        <Reveal>{children}</Reveal>
      </div>
    </section>
  );
}

export default function Features() {
  const samples = saved.samples as unknown as SavedSample[];
  const risk = samples.find((one) => one.routes.includes("risk"))!;
  const both = samples.find((one) => one.routes.includes("records") && one.sources.length > 0)!;
  const source = both.sources[0]!;
  const notice = both.notices.find((one) => one.id === source.notice_id)!;
  return (
    <>
    <PublicHeader />
    <main id="main">
      <Opening title="Three ways into one school." note="What works today">
        <p>
          Each login opens its own rooms and no others. The pieces below are the real ones from the
          product, filled with saved answers from the test run of {shortDate(saved.source.run_started)}. Press them.
        </p>
      </Opening>
      <Login
        role="teacher"
        Mark={BellLine}
        say="Early Bell tells you which students to check on this morning, and why."
        more={["Attendance and marks of each flagged student, week by week", "The students, teachers and week of your classes", "Questions about your own classes, answered from the records", "A caution with every score: it is an estimate, not a verdict"]}
      >
        <SavedAnswer sample={risk} />
      </Login>
      <Login
        role="parent"
        Mark={Child}
        say="Your child’s school year on one page, and an answer with its source when you have a question."
        more={["Attendance, results and today’s lessons for each child", "The school’s notices, in one place", "Questions in English or Hinglish"]}
      >
        <SavedAnswer sample={both} />
      </Login>
      <Login
        role="admin"
        Mark={Home}
        say="The office sees the whole school at a glance and pins the notices that everyone reads."
        more={["IDs for staff, students and parents, one by one or from a file", "Classes, subjects and a timetable that refuses a clash and says why", "A history of who changed what", "A notice from a text or PDF file, ready for the assistant at once", "Older notices step back when a newer one replaces them"]}
      >
        <PinnedNotice notice={notice} source={source} />
      </Login>
      <div className="mx-auto flex max-w-[90rem] flex-wrap items-center justify-between gap-6 px-5 py-14 sm:px-8 lg:px-16">
        <p className="max-w-xl font-serif text-3xl leading-10">See it from the inside. The demo school is open.</p>
        <Link href="/login" className="button min-h-12 px-6">Choose a login<Arrow className="size-5" /></Link>
      </div>
    </main>
    <PublicFooter />
    </>
  );
}
