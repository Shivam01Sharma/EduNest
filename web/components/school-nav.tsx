"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BellLine, Child, Home, Paper, People, Room, Speak } from "./icons";
import { Glider } from "./motion";

const MARKS: Record<string, typeof Home> = {
  "/overview": Home,
  "/people": People,
  "/classes": Room,
  "/notices": Paper,
  "/ask": Speak,
  "/early-bell": BellLine,
  "/children": Child,
};

export function SchoolNav({ pages }: { pages: { href: string; name: string }[] }) {
  const here = usePathname();
  return (
    <nav aria-label="School" className="relative flex flex-wrap gap-1 pb-2 lg:mt-8 lg:flex-col lg:flex-nowrap lg:px-3 lg:pb-0">
      <Glider className="rounded-md bg-sheet" />
      {pages.map(({ href, name }) => {
        const Mark = MARKS[href]!;
        return (
          <Link
            key={href}
            href={href}
            aria-current={here === href ? "page" : undefined}
            className="relative flex min-h-11 shrink-0 items-center gap-2.5 rounded-md px-3 font-medium transition-colors hover:bg-on-panel/15 aria-[current=page]:bg-sheet aria-[current=page]:text-ink in-data-glides:aria-[current=page]:bg-transparent"
          >
            <Mark className="size-5 max-sm:hidden" />
            {name}
          </Link>
        );
      })}
    </nav>
  );
}
