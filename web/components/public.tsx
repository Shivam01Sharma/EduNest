import Link from "next/link";
import { PublicNav } from "./public-nav";
import { ThemeButton } from "./theme-button";
import { Wordmark } from "./wordmark";

/** The top of every page that needs no login. */
export function PublicHeader() {
  return (
    <header className="mx-auto flex max-w-[90rem] flex-wrap items-center justify-between gap-x-4 px-5 py-3 sm:px-8">
      <Link href="/" aria-label="EduNest, front page" className="logo-hops flex min-h-11 items-center">
        <Wordmark plays />
      </Link>
      <ThemeButton className="hover:bg-wash sm:order-last" />
      <PublicNav />
    </header>
  );
}

/** A part of the page: its name is written in the margin, left of the red line. */
export function Section({ name, id, children }: { name: string; id?: string; children: React.ReactNode }) {
  return (
    <section id={id} className="grid grid-cols-[minmax(0,1fr)] lg:grid-cols-[13rem_1fr]">
      <h2 className="px-5 pt-14 text-2xl sm:px-8 lg:pt-20 lg:pr-6">{name}</h2>
      <div className="min-w-0 px-5 pt-6 pb-4 sm:px-8 lg:border-l-2 lg:border-margin lg:pt-20 lg:pl-12">{children}</div>
    </section>
  );
}

/** The first lines of a public page, on ruled paper. */
export function Opening({ title, note, children }: { title: string; note: string; children: React.ReactNode }) {
  return (
    <div className="grid border-y border-rule lg:grid-cols-[13rem_1fr]">
      <p className="hidden px-8 pt-16 font-mono text-xs leading-6 text-soft lg:block">{note}</p>
      <div className="px-5 py-10 sm:px-8 lg:border-l-2 lg:border-margin lg:py-14 lg:pl-12">
        <h1 className="ruled max-w-4xl text-[2.6rem] leading-[3rem] [--line:3rem] sm:text-[3.6rem] sm:leading-[4.2rem] sm:[--line:4.2rem]">
          {title}
        </h1>
        <div className="mt-8 max-w-3xl text-lg leading-8">{children}</div>
      </div>
    </div>
  );
}

export function PublicFooter() {
  return (
    <footer className="mt-20 bg-panel text-on-panel">
      <div className="mx-auto flex max-w-[90rem] flex-wrap items-center justify-between gap-x-12 gap-y-5 px-5 py-10 sm:px-8">
        <Wordmark />
        <p className="max-w-2xl text-sm leading-6">
        All schools, people and notices here are invented. The risk model learned from UK university data
        and is not proven for Indian schools.
        </p>
      </div>
    </footer>
  );
}
