import type { Metadata } from "next";
import Link from "next/link";
import { Check } from "@/components/icons";
import { Page } from "@/components/page";
import { counted } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { SetupCounts } from "@/lib/types";

export const metadata: Metadata = { title: "Setup guide" };

/** The path of a new school. Every tick comes from a count in the database, never from a click. */
export default async function Setup() {
  await only("admin");
  const have = await get<SetupCounts>("/setup");
  const steps = [
    { name: "Classes", have: have.classes, word: counted(have.classes, "class", "classes"), say: "Put the first register on the shelf, like 9-A.", href: "/classes", go: "Add classes" },
    { name: "Subjects", have: have.subjects, word: counted(have.subjects, "subject"), say: "Name what you teach, and group it into departments.", href: "/classes?show=subjects", go: "Add subjects" },
    { name: "Teachers", have: have.teachers, word: counted(have.teachers, "teacher"), say: "Each one gets a login name and a starting password.", href: "/people?show=staff", go: "Add teachers" },
    { name: "Students", have: have.students, word: counted(have.students, "student"), say: "One by one, or a whole class from a file.", href: "/people?show=students", go: "Add students" },
    { name: "Timetable", have: have.lessons, word: counted(have.lessons, "lesson"), say: "Set the bell times, then place the lessons of each class.", href: "/timetable", go: "Plan the week" },
  ];
  const ready = steps.filter((one) => one.have > 0).length;
  const next = steps.findIndex((one) => one.have === 0);
  return (
    <Page title="Setup guide" intro={ready === 5 ? "All five steps are done. Your school is ready." : `${ready} of 5 steps done. Go on with “${steps[next]!.name}”.`}>
      <ol className="max-w-3xl">
        {steps.map(({ name, have: count, word, say, href, go }, at) => (
          <li key={name} style={{ "--i": at } as React.CSSProperties} aria-current={at === next ? "step" : undefined} className="relative flex gap-5 pb-8 last:pb-0 sm:gap-7">
            {at < 4 && <span aria-hidden="true" className="absolute top-12 bottom-0 left-[1.4375rem] w-0.5 bg-rule" />}
            {at < 4 && count > 0 && <span aria-hidden="true" className="path-line absolute top-12 bottom-0 left-[1.4375rem] w-0.5 bg-leaf" />}
            <span className={`relative grid size-12 shrink-0 place-items-center rounded-full border-2 font-serif text-xl ${count > 0 ? "border-leaf bg-leaf-wash text-leaf" : at === next ? "border-marigold bg-wash" : "border-edge bg-sheet text-soft"}`}>
              {count > 0 ? <Check className="tick size-6" /> : at + 1}
            </span>
            <div className={`sheet grow p-5 ${at === next ? "border-marigold" : ""}`}>
              <h2 className="text-2xl">{name}<span className="sr-only">{count > 0 ? ", done" : ", not done yet"}</span></h2>
              <p className="mt-1 leading-7 text-soft">{count > 0 ? `${word} in the school.` : say}</p>
              <Link href={href} className={`${at === next ? "button" : "link inline-flex min-h-11 items-center"} mt-2`}>{count > 0 ? `Open ${name.toLowerCase()}` : go}</Link>
            </div>
          </li>
        ))}
      </ol>
    </Page>
  );
}
