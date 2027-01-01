import { signOut } from "@/app/actions";
import { SchoolNav } from "@/components/school-nav";
import { ThemeButton } from "@/components/theme-button";
import { Wordmark } from "@/components/wordmark";
import { PAGES } from "@/lib/roles";
import { getMe, getSchool } from "@/lib/server";

const ROLE = { admin: "School admin", teacher: "Teacher", parent: "Parent" };

/** The register's navy spine, with the page beside it. */
export default async function SchoolLayout({ children }: { children: React.ReactNode }) {
  const [me, school] = await Promise.all([getMe(), getSchool()]);
  return (
    <div className="lg:grid lg:grid-cols-[15rem_1fr]">
      <header className="flex flex-wrap items-center justify-between gap-x-4 bg-panel px-4 pt-2 text-on-panel lg:sticky lg:top-0 lg:h-dvh lg:flex-col lg:flex-nowrap lg:items-stretch lg:justify-start lg:overflow-y-auto lg:px-0 lg:py-6">
        <div className="lg:px-6">
          <Wordmark />
          <p className="hidden text-sm leading-6 opacity-85 lg:mt-3 lg:block">{school.name}</p>
        </div>
        <div className="order-last w-full lg:order-none">
          <SchoolNav pages={PAGES[me.role]} />
        </div>
        <div className="flex items-center gap-1 lg:mt-auto lg:flex-wrap lg:px-6">
          <p className="hidden w-full leading-6 lg:block">
            {me.full_name}
            <span className="block text-sm opacity-85">{ROLE[me.role]}, demo account</span>
          </p>
          <form action={signOut} className="lg:-ml-2">
            <button className="min-h-11 px-2 text-sm font-medium underline decoration-marigold decoration-2 underline-offset-4">
              Sign out
            </button>
          </form>
          <ThemeButton className="hover:bg-on-panel/15 lg:ml-auto" />
        </div>
      </header>
      {children}
    </div>
  );
}
