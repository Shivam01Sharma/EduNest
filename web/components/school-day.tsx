"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { SchoolDrawing } from "./school-drawing";

const HOURS = [
  {
    hour: "morning",
    name: "Morning",
    title: "The bell, before the lesson",
    text: "A teacher opens Early Bell. It lists the students to check on today, and gives the reasons in plain words.",
    who: "Teacher",
    more: { href: "/features#teacher", name: "See what a teacher gets" },
  },
  {
    hour: "lesson",
    name: "Lesson",
    title: "Who teaches what, and when",
    text: "The day’s line follows the school clock. A parent sees which lesson the child is in and what comes next.",
    who: "Parent",
    more: { href: "/features#parent", name: "See what a parent gets" },
  },
  {
    hour: "homework",
    name: "Homework time",
    title: "A question at the kitchen table",
    text: "How did the last exam go? Is the attendance enough? The answer comes from the school’s records, in English or Hinglish.",
    who: "Parent",
    more: { href: "#answers", name: "Read a real answer" },
  },
  {
    hour: "evening",
    name: "Evening",
    title: "One notice, and everybody knows",
    text: "The office pins a notice for tomorrow. Parents can read it at once, and the assistant can answer from it.",
    who: "School admin",
    more: { href: "/features#admin", name: "See what the office gets" },
  },
] as const;

/** One school day, hour by hour. The picture stays while the hours pass beside it. */
export function SchoolDay() {
  const [now, setNow] = useState(0);
  const list = useRef<HTMLOListElement>(null);
  useEffect(() => {
    const watch = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) if (entry.isIntersecting) setNow(Number((entry.target as HTMLElement).dataset.at));
      },
      { rootMargin: "-45% 0px -45% 0px" }, // the hour that is in the middle of the screen
    );
    for (const one of list.current!.children) watch.observe(one);
    return () => watch.disconnect();
  }, []);
  const hour = HOURS[now]!;
  return (
    <div className="grid gap-x-14 xl:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]">
      <div className="sticky top-0 z-10 sm:top-[4.25rem] -mx-5 self-start bg-paper px-5 pt-3 pb-4 sm:mx-0 sm:px-0 xl:top-24 xl:pt-0">
        <div data-hour={hour.hour} className="school-sky day-passes relative overflow-hidden rounded-2xl shadow-[0_26px_50px_-28px_rgb(var(--shade)/0.7)]">
          <SchoolDrawing className="h-52 w-full overflow-visible pt-8 sm:h-72 xl:h-[27rem]" />
          <p className="absolute top-3 left-3 rounded-sm bg-[#ffffff] px-3 py-1 font-mono text-sm font-medium text-navy">{hour.name}</p>
        </div>
      </div>
      <ol ref={list}>
        {HOURS.map(({ hour, name, title, text, who, more }, at) => (
          <li
            key={hour}
            data-at={at}
            aria-current={at === now ? "step" : undefined}
            className="flex min-h-56 flex-col justify-center border-l-2 border-rule py-8 pl-6 transition-colors duration-200 aria-[current=step]:border-marigold xl:min-h-[27rem]"
          >
            <p className="font-mono text-sm text-soft">{name} · {who}</p>
            <h3 className="mt-2 text-3xl">{title}</h3>
            <p className="mt-3 max-w-md text-lg leading-8">{text}</p>
            <p className="mt-3"><Link href={more.href} className="link inline-flex min-h-11 items-center">{more.name}</Link></p>
          </li>
        ))}
      </ol>
    </div>
  );
}
