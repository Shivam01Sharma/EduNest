"use client";

import { Half } from "./icons";

export function ThemeButton({ className = "" }: { className?: string }) {
  function change() {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("theme", next);
    } catch {
      // Storage is blocked: the choice lasts until the page is closed.
    }
  }
  return (
    <button
      type="button"
      onClick={change}
      aria-label="Change between light and dark"
      title="Change between light and dark"
      className={`grid size-11 place-items-center rounded-full ${className}`}
    >
      <Half className="size-5" />
    </button>
  );
}
