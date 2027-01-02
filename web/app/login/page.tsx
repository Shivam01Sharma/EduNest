import type { Metadata } from "next";
import Link from "next/link";
import { DemoDoors } from "@/components/demo-doors";
import { LoginForm } from "@/components/login-form";
import { SchoolDrawing } from "@/components/school-drawing";
import { StillButton } from "@/components/still-button";
import { ThemeButton } from "@/components/theme-button";
import { Tagline } from "@/components/tagline";
import { Symbol } from "@/components/wordmark";

export const metadata: Metadata = { title: "School login", description: "Log in to your school, or walk into the demo school." };

/** The school gate on one side, the form on the other. */
export default async function Login({ searchParams }: PageProps<"/login">) {
  const { ended } = await searchParams;
  return (
    <div className="grid min-h-dvh lg:grid-cols-[1.05fr_1fr]">
      <header className="school-sky day-starts relative flex flex-col overflow-hidden text-(--d-text) max-lg:h-56 lg:sticky lg:top-0 lg:h-dvh">
        <Link href="/" aria-label="EduNest, front page" className="logo-hops relative z-10 m-5 flex w-fit items-center gap-3 sm:m-8 sm:gap-4">
          <Symbol plays className="size-12 sm:size-20 lg:size-24" />
          <span className="font-serif text-3xl font-semibold tracking-tight sm:text-5xl lg:text-6xl">EduNest</span>
        </Link>
        <p className="relative z-10 mt-2 max-w-xl px-10 font-serif text-4xl leading-tight text-balance xl:text-[2.75rem] max-lg:hidden"><Tagline /></p>
        <SchoolDrawing birds view="-120 -10 890 470" className="absolute bottom-0 w-full overflow-visible max-lg:left-[24%] max-lg:h-[86%] lg:inset-x-0 lg:h-[56%]" />
        <StillButton className="bottom-3 left-3" />
      </header>
      <main id="main" className="flex flex-col px-5 pb-10 sm:px-12 xl:px-20">
        <ThemeButton className="mt-3 ml-auto hover:bg-wash" />
        <div className="mx-auto my-auto w-full max-w-xl">
          <h1 className="text-4xl sm:text-5xl">Come in</h1>
          <p className="mt-3 text-lg leading-8">Use the login name or email, and the password, that your school gave you.</p>
          {ended && (
            <p role="alert" className="mt-6 rounded-md border border-marigold bg-wash px-4 py-3">
              Your session has ended. Log in again to come back.
            </p>
          )}
          <LoginForm />
          <section aria-labelledby="demo" className="mt-10 border-t border-rule pt-7">
            <h2 id="demo" className="text-2xl">Only looking around?</h2>
            <p className="mt-1 mb-5 leading-7 text-soft">Walk into the demo school. No password needed, and everyone in it is invented.</p>
            <DemoDoors small />
          </section>
        </div>
      </main>
    </div>
  );
}
