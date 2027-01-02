"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BellLine, Calendar, Child, Clock, Gear, Home, Paper, People, Room, Speak } from "./icons";
import { Glider } from "./motion";

const MARKS: Record<string, typeof Home> = {
  "/overview": Home,
  "/people": People,
  "/classes": Room,
  "/notices": Paper,
  "/ask": Speak,
  "/early-bell": BellLine,
  "/children": Child,
  "/timetable": Calendar,
  "/history": Clock,
  "/settings": Gear,
};

export function SchoolNav({ pages }: { pages: { href: string; name: string }[] }) {
  const here = usePathname();
  return (
    <nav aria-label="School" className="relative flex flex-wrap gap-1 pb-2 lg:mt-8 lg:flex-col lg:flex-nowrap lg:px-3 lg:pb-0">
      <Glider className="rounded-xl bg-accent-wash" />
      {pages.map(({ href, name }) => {
        const Mark = MARKS[href]!;
        return (
          <Link
            key={href}
            href={href}
            aria-current={here === href ? "page" : undefined}
            className="relative flex min-h-11 shrink-0 items-center gap-2.5 rounded-xl px-3 font-medium transition-colors hover:bg-accent-wash/60 aria-[current=page]:bg-accent-wash aria-[current=page]:text-accent in-data-glides:aria-[current=page]:bg-transparent"
          >
            <Mark className="size-5 max-sm:hidden" />
            {name}
          </Link>
        );
      })}
    </nav>
  );
}
