"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/features", name: "Features" },
  { href: "/wall", name: "The Wall" },
  { href: "/proof", name: "Proof" },
];

export function PublicNav() {
  const here = usePathname();
  return (
    <nav aria-label="Main" className="flex w-full items-center gap-x-4 max-sm:text-[0.9375rem] sm:gap-x-6 sm:ml-auto sm:w-auto">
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
      <Link href="/login" className="button max-sm:ml-auto max-sm:px-4">School login</Link>
    </nav>
  );
}
