"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/wall", name: "The Wall" },
  { href: "/proof", name: "Proof" },
];

export function PublicNav() {
  const here = usePathname();
  return (
    <nav aria-label="Main" className="flex w-full items-center gap-x-6 sm:ml-auto sm:w-auto">
      {LINKS.map(({ href, name }) => (
        <Link
          key={href}
          href={href}
          aria-current={here === href ? "page" : undefined}
          className="flex min-h-11 items-center font-medium decoration-royal decoration-2 underline-offset-8 hover:underline aria-[current=page]:underline"
        >
          {name}
        </Link>
      ))}
      <Link href="/#sign-in" className="button max-sm:ml-auto">Open the demo</Link>
    </nav>
  );
}
