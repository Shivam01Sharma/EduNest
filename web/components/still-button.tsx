"use client";

import { useState } from "react";

/** Stops and starts the birds in the picture around it. Movement that goes on needs such a button. */
export function StillButton({ className = "" }: { className?: string }) {
  const [still, setStill] = useState(false);
  return (
    <button
      type="button"
      onClick={(event) => {
        event.currentTarget.closest<HTMLElement>(".school-sky")!.dataset.still = still ? "no" : "yes";
        setStill(!still);
      }}
      aria-label={still ? "Let the birds fly" : "Stop the birds"}
      title={still ? "Let the birds fly" : "Stop the birds"}
      className={`absolute z-10 grid size-11 place-items-center rounded-full border border-rule bg-sheet shadow-md transition-transform duration-150 hover:scale-105 motion-reduce:hidden ${className}`}
    >
      <svg viewBox="0 0 20 20" aria-hidden="true" className="size-5" fill="currentColor">
        <path d={still ? "M6 3.500v13l11-6.500Z" : "M5 4h3.500v12H5zM11.500 4H15v12h-3.500z"} />
      </svg>
    </button>
  );
}
