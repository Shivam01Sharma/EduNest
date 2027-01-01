"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function SchoolNav({ pages }: { pages: { href: string; name: string }[] }) {
  const here = usePathname();
  return (
    <nav aria-label="School" className="flex flex-wrap gap-x-1 lg:mt-10 lg:flex-col lg:flex-nowrap lg:gap-1">
      {pages.map(({ href, name }) => (
        <Link
          key={href}
          href={href}
          aria-current={here === href ? "page" : undefined}
          className="flex min-h-11 shrink-0 items-center border-marigold px-3 font-medium opacity-80 focus-visible:-outline-offset-3 hover:opacity-100 aria-[current=page]:border-b-3 aria-[current=page]:opacity-100 lg:px-6 lg:aria-[current=page]:border-b-0 lg:aria-[current=page]:border-l-4 lg:aria-[current=page]:pl-5"
        >
          {name}
        </Link>
      ))}
    </nav>
  );
}
