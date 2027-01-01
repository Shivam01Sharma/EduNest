import Link from "next/link";

export const metadata = { title: "Page not found" };

export default function NotFound() {
  return (
    <main id="main" className="px-5 py-16 sm:px-12">
      <div className="max-w-xl border-l-2 border-margin pl-6">
        <h1 className="text-3xl">There is no such page</h1>
        <p className="mt-3 leading-7 text-soft">The address is wrong, or your account cannot open it.</p>
        <Link href="/" className="mt-6 inline-flex min-h-11 items-center bg-ink px-5 font-medium text-paper">
          Go to the front page
        </Link>
      </div>
    </main>
  );
}
