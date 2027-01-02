import Link from "next/link";
import { Symbol } from "@/components/wordmark";

export const metadata = { title: "Page not found" };

export default function NotFound() {
  return (
    <main id="main" className="grid min-h-dvh place-items-center px-5 py-16">
      <div className="max-w-xl">
        <Symbol className="mb-8 size-24" />
        <h1 className="text-3xl">There is no such page</h1>
        <p className="mt-3 leading-7 text-soft">The address is wrong, or your account cannot open it.</p>
        <Link href="/" className="button mt-6">
          Go to the front page
        </Link>
      </div>
    </main>
  );
}
