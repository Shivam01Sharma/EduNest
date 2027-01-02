import Link from "next/link";
import { PublicNav } from "./public-nav";
import { SchoolDrawing } from "./school-drawing";
import { Tagline } from "./tagline";
import { ThemeButton } from "./theme-button";
import { Wordmark } from "./wordmark";

/** The top of every page that needs no login. */
export function PublicHeader() {
  return (
    <header className="z-30 border-b border-rule bg-sheet/85 backdrop-blur-md sm:sticky sm:top-0">
      <div className="mx-auto flex max-w-[90rem] flex-wrap items-center justify-between gap-x-4 px-5 py-2.5 sm:px-8 lg:px-16">
      <Link href="/" aria-label="EduNest, front page" className="logo-hops flex min-h-11 items-center">
        <Wordmark plays />
      </Link>
      <ThemeButton className="hover:bg-sky-wash sm:order-last" />
      <PublicNav />
      </div>
    </header>
  );
}

const TONES = { paper: "", sky: "bg-sky-wash", mint: "bg-mint-wash", peach: "bg-peach-wash" };

/** A part of the page over its full width. The tones are the sky, the trees and the sun of the drawn school. */
export function Section({ name, id, tone = "paper", children }: { name: string; id?: string; tone?: keyof typeof TONES; children: React.ReactNode }) {
  return (
    <section id={id} className={TONES[tone]}>
      <div className="mx-auto max-w-[90rem] px-5 py-14 sm:px-8 lg:px-16 lg:py-24">
        <h2 className="text-4xl sm:text-5xl">{name}</h2>
        <div className="mt-6 lg:mt-9">{children}</div>
      </div>
    </section>
  );
}

/** The first lines of a public page, under the sky of the school. */
export function Opening({ title, note, children }: { title: string; note: string; children: React.ReactNode }) {
  return (
    <div className="school-sky relative overflow-hidden text-(--d-text)">
      <div className="mx-auto max-w-[90rem] lg:min-h-[25rem]">
        <div className="relative z-10 px-5 pt-10 sm:px-8 lg:w-[62%] lg:pt-16 lg:pb-16 lg:pl-16">
          <p className="font-mono text-sm">{note}</p>
          <h1 className="mt-3 max-w-3xl text-[2.6rem] leading-[1.1] sm:text-[3.6rem]">{title}</h1>
          <div className="mt-5 max-w-2xl text-lg leading-8">{children}</div>
        </div>
        <SchoolDrawing className="h-56 w-full overflow-visible max-lg:mt-4 lg:absolute lg:right-[max(0px,calc(50%-45rem))] lg:bottom-0 lg:h-[22rem] lg:w-[40%] lg:max-w-[38rem]" />
      </div>
    </div>
  );
}

export function PublicFooter() {
  return (
    <footer className="[--home:#ffc65c] bg-panel text-on-panel">
      <div className="mx-auto flex max-w-[90rem] flex-wrap items-center justify-between gap-x-12 gap-y-5 px-5 py-10 sm:px-8 lg:px-16">
        <div>
          <Wordmark />
          <p className="mt-3 pb-3 font-serif text-2xl"><Tagline /></p>
        </div>
        <p className="max-w-2xl text-sm leading-6">
        All schools, people and notices here are invented. The risk model learned from UK university data
        and is not proven for Indian schools.
        </p>
      </div>
    </footer>
  );
}
