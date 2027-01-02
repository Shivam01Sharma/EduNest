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
    <nav aria-label="Main" className="flex w-full items-center whitespace-nowrap max-sm:-ml-2 max-sm:text-[0.9375rem] sm:gap-x-1 sm:ml-auto sm:w-auto">
      {LINKS.map(({ href, name }) => (
        <Link
          key={href}
          href={href}
          aria-current={here === href ? "page" : undefined}
          className="flex min-h-11 items-center rounded-full px-2 font-medium transition-colors hover:bg-sky-wash aria-[current=page]:bg-accent-wash aria-[current=page]:text-link sm:px-4"
        >
          {name}
        </Link>
      ))}
      <Link href="/login" className="button !rounded-full max-sm:ml-auto max-sm:px-3.5 sm:ml-3">School login</Link>
    </nav>
  );
}
