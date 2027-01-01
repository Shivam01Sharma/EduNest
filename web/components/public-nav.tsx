"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/wall", name: "The Wall" },
  { href: "/proof", name: "Proof" },
  { href: "/#sign-in", name: "Open the demo" },
];

export function PublicNav() {
  const here = usePathname();
  return (
    <nav aria-label="Main" className="flex w-full gap-x-6 sm:ml-auto sm:w-auto">
      {LINKS.map(({ href, name }) => (
        <Link
          key={href}
          href={href}
          aria-current={here === href ? "page" : undefined}
          className="flex min-h-11 items-center font-medium decoration-marigold decoration-2 underline-offset-4 hover:underline aria-[current=page]:underline"
        >
          {name}
        </Link>
      ))}
    </nav>
  );
}
