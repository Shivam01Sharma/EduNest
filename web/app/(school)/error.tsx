"use client";

import { useRouter } from "next/navigation";
import { startTransition } from "react";

export default function PageError({ reset }: { error: Error; reset: () => void }) {
  const router = useRouter();
  function again() {
    startTransition(() => {
      router.refresh();
      reset();
    });
  }
  return (
    <main id="main" className="px-5 py-16 sm:px-12">
      <div role="alert" className="max-w-xl border-l-2 border-margin pl-6">
        <h1 className="text-3xl">This page could not be read</h1>
        <p className="mt-3 leading-7 text-soft">
          The school’s records did not answer. Nothing has been changed.
        </p>
        <button type="button" onClick={again} className="mt-6 min-h-11 bg-ink px-5 font-medium text-paper">
          Try again
        </button>
      </div>
    </main>
  );
}
