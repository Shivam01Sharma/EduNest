import type { Notice, Source } from "@/lib/types";
import { Count, Progress, Ring } from "./charts";
import { Reveal } from "./motion";
import type { SavedSample } from "./sample";

/** What each route brings back, shown with saved answers from the test run. Nothing here is made up. */
export function ThreeRoutes({ samples }: { samples: SavedSample[] }) {
  const sourced = samples.find((one) => one.sources.length > 0);
  const register = samples.flatMap((one) => one.tools).find((use) => use.tool === "attendance")?.result;
  const signal = samples.flatMap((one) => one.tools).find((use) => use.tool === "student_risk")?.result;
  const source = sourced?.sources[0];
  const notice = sourced?.notices.find((one) => one.id === source?.notice_id);
  return (
    <ol>
      <Stop name="Notices" look="bg-royal text-white" text="Finds the school notice that answers the question and marks the exact sentence. If no notice supports an answer, EduNest says it could not find one.">
        {source && notice && <Quoted source={source} notice={notice} />}
      </Stop>
      <Stop name="Records" look="bg-royal text-white" text="Reads attendance, results and the timetable from the school’s database, only for the people you are allowed to see.">
        {register && <Days days={register} />}
      </Stop>
      <Stop name="Risk" look="bg-brick text-on-brick" text="Asks a trained model which students to check on, for teachers and the school admin. A parent never sees a score or a hint of one.">
        {signal && <Score risk={signal} />}
      </Stop>
    </ol>
  );
}

function Stop({ name, look, text, children }: { name: string; look: string; text: string; children: React.ReactNode }) {
  return (
    <li className="relative pb-14 pl-9 before:absolute before:top-3 before:bottom-0 before:left-[0.4375rem] before:w-px before:bg-edge last:pb-0 last:before:hidden sm:pl-12">
      <span aria-hidden="true" className="absolute top-1.5 left-0 size-3.5 rounded-full border-2 border-edge bg-paper" />
      <Reveal className="grid items-start gap-x-12 gap-y-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
        <div>
          <h3 className={`ribbon-end inline-flex h-8 animate-unroll items-center pr-7 pl-3 font-mono text-sm font-medium tracking-normal ${look}`}>
            {name}
          </h3>
          <p className="mt-4 max-w-md text-lg leading-8">{text}</p>
        </div>
        {children}
      </Reveal>
    </li>
  );
}

function Quoted({ source, notice }: { source: Source; notice: Notice }) {
  return (
    <figure className="sheet p-5 sm:p-6">
      <figcaption className="font-serif text-xl">{notice.title}</figcaption>
      <p className="mt-3 border-l-2 border-margin pl-4 leading-8">
        {notice.body.slice(0, source.start)}
        <mark className="bg-wash px-0.5 text-ink underline decoration-marigold decoration-2 underline-offset-4">
          {notice.body.slice(source.start, source.end)}
        </mark>
        {notice.body.slice(source.end)}
      </p>
    </figure>
  );
}

function Days({ days }: { days: Record<string, unknown> }) {
  const parts = [
    { name: "Present", value: Number(days.days_present), look: "stroke-link", box: "bg-link" },
    { name: "Late", value: Number(days.days_late), look: "stroke-link/45", box: "bg-link/45" },
    { name: "Absent", value: Number(days.days_absent), look: "stroke-marigold", box: "bg-marigold" },
  ];
  const { name, class_name } = days.student as { name: string; class_name: string };
  return (
    <figure className="sheet flex flex-wrap items-center gap-x-8 gap-y-5 p-5 sm:p-6">
      <Ring parts={parts}>
        <span className="text-2xl font-semibold"><Count value={Number(days.attended_percent)} end="%" /></span>
      </Ring>
      <figcaption>
        <span className="font-serif text-xl">{name}, {class_name}</span>
        <ul className="mt-3 space-y-1">
          {parts.map((part) => (
            <li key={part.name} className="grid grid-cols-[1rem_5rem_auto] items-center gap-2">
              <span aria-hidden="true" className={`size-3 rounded-xs ${part.box}`} />
              {part.name}
              <span className="font-mono text-sm">{part.value} days</span>
            </li>
          ))}
        </ul>
      </figcaption>
    </figure>
  );
}

function Score({ risk }: { risk: Record<string, unknown> }) {
  const { name, class_name } = risk.student as { name: string; class_name: string };
  return (
    <figure className="sheet p-5 sm:p-6">
      <figcaption className="flex flex-wrap items-baseline justify-between gap-x-6">
        <span className="font-serif text-xl">{name}, {class_name}</span>
        <span>{risk.flagged ? "Flagged" : "Not flagged"}</span>
      </figcaption>
      <p className="my-3 font-mono text-3xl">{String(risk.score)}</p>
      <Progress percent={Number(risk.score) * 100} look="bg-brick" />
      <p className="mt-1.5 flex justify-between font-mono text-xs text-soft"><span>0</span><span>1</span></p>
      <p className="mt-3 text-sm leading-6 text-soft">{String(risk.note)}</p>
    </figure>
  );
}
