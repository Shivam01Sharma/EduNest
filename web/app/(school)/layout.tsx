import Link from "next/link";
import { signOut } from "@/app/actions";
import { SchoolNav } from "@/components/school-nav";
import { ThemeButton } from "@/components/theme-button";
import { Wordmark } from "@/components/wordmark";
import { HOME, LOGINS, PAGES } from "@/lib/roles";
import { getMe, getSchool } from "@/lib/server";

/** A light bar with the pages of this login in its own colour, and the page beside it. */
export default async function SchoolLayout({ children }: { children: React.ReactNode }) {
  const [me, school] = await Promise.all([getMe(), getSchool()]);
  return (
    <div data-login={me.role} className="lg:grid lg:grid-cols-[15.5rem_1fr]">
      <header className="flex flex-wrap items-center justify-between gap-x-4 border-b border-rule bg-sheet px-4 pt-2 lg:border-r lg:border-b-0 lg:sticky lg:top-0 lg:h-dvh lg:flex-col lg:flex-nowrap lg:items-stretch lg:justify-start lg:overflow-y-auto lg:px-0 lg:py-6">
        <div className="lg:px-6">
          <Link href={HOME[me.role]} aria-label="EduNest, your first page" className="logo-hops flex w-fit min-h-11 items-center"><Wordmark /></Link>
          <p className="hidden text-sm leading-6 text-soft lg:mt-3 lg:block">{school.name}</p>
        </div>
        <div className="order-last w-full lg:order-none">
          <SchoolNav pages={PAGES[me.role]} />
        </div>
        <div className="flex items-center gap-1 lg:mx-6 lg:mt-auto lg:flex-wrap lg:border-t lg:border-rule lg:pt-5">
          <p className="hidden w-full leading-6 lg:block">
            <span className="mb-2 block w-fit rounded-full bg-accent-wash px-3 text-xs leading-6 font-medium text-accent">
              {LOGINS[me.role]}
            </span>
            {me.full_name}
            <span className="block text-sm">Demo account</span>
          </p>
          <form action={signOut} className="lg:-ml-2">
            <button className="min-h-11 rounded-md px-2 text-sm font-medium underline underline-offset-4 transition-colors hover:bg-accent-wash">
              Sign out
            </button>
          </form>
          <ThemeButton className="hover:bg-accent-wash lg:ml-auto" />
        </div>
      </header>
      {children}
    </div>
  );
}
