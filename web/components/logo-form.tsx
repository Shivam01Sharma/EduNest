"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { Problem, Toast } from "./form";
import { Symbol } from "./wordmark";

const MAX_BYTES = 1024 * 1024;

/** The logo of the school. The API opens the picture itself and keeps only a small new copy. */
export function LogoForm({ school, version }: { school: string; version: number }) {
  const router = useRouter();
  const [problem, setProblem] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [working, start] = useTransition();

  function send(method: "POST" | "DELETE", file?: File) {
    setDone(null);
    if (file && !/\.(png|jpe?g|webp)$/i.test(file.name)) return setProblem("Choose a PNG, JPEG or WebP picture. SVG files are not accepted.");
    if (file && file.size > MAX_BYTES) return setProblem("The picture is larger than 1 MB.");
    setProblem(null);
    const body = file ? new FormData() : undefined;
    if (file) body!.set("file", file);
    start(async () => {
      try {
        const response = await fetch("/api/school/logo", { method, body });
        if (!response.ok) {
          const { detail } = (await response.json().catch(() => ({}))) as { detail?: unknown };
          return setProblem(response.status === 401 ? "Your session has ended. Log in again." : typeof detail === "string" ? `${detail}.` : "The logo was not saved. Please try again.");
        }
        setDone(file ? "The logo is saved. Everyone in the school sees it." : "The logo is taken away.");
        router.refresh();
      } catch {
        setProblem("The school is not answering. Please try again in a minute.");
      }
    });
  }

  return (
    <section aria-labelledby="logo" className="sheet p-5 sm:p-7">
      <h2 id="logo" className="text-2xl">School logo</h2>
      <div className="mt-4 grid h-44 place-items-center rounded-md border border-rule bg-white p-4">
        {version > 0 ? (
          // eslint-disable-next-line @next/next/no-img-element -- private, and small already
          <img src={`/api/school/logo?v=${version}`} alt={`Logo of ${school}`} className="max-h-full max-w-full object-contain" />
        ) : (
          <span className="flex flex-col items-center gap-2 text-navy"><Symbol className="size-16" />No logo yet</span>
        )}
      </div>
      <p className="mt-3 text-sm leading-6 text-soft">PNG, JPEG or WebP, up to 1 MB. It stands beside the school’s name in the menu.</p>
      <div className="mt-3 empty:hidden"><Problem>{problem}</Problem></div>
      <div className="mt-4 flex flex-wrap gap-3">
        <label className={`button cursor-pointer has-focus-visible:outline-3 has-focus-visible:outline-marigold ${working ? "opacity-60" : ""}`}>
          {working ? "One moment" : version > 0 ? "Choose another" : "Choose a picture"}
          <input type="file" aria-label="Logo file" accept=".png,.jpg,.jpeg,.webp" disabled={working} className="sr-only" onChange={(event) => { const file = event.target.files?.[0]; event.target.value = ""; if (file) send("POST", file); }} />
        </label>
        {version > 0 && <button type="button" disabled={working} onClick={() => send("DELETE")} className="button-quiet">Take it away</button>}
      </div>
      <Toast>{done}</Toast>
    </section>
  );
}
