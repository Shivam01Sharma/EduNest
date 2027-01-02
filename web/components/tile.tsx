import type { Clock } from "./icons";
import { Next } from "./icons";

/** A tile with one figure that leads to where it comes from. */
export function Tile({ href, Mark, name, note, children, trend }: {
  href: string;
  Mark: typeof Clock;
  name: string;
  note: string;
  children: React.ReactNode;
  trend?: React.ReactNode;
}) {
  return (
    <a href={href} className="group flex flex-col bg-sheet p-5 transition-colors hover:bg-accent-wash focus-visible:z-10">
      <span className="flex items-center gap-2 text-sm font-medium">
        <Mark className="size-5 text-accent" />
        {name}
        <Next className="ml-auto size-4 text-soft transition-transform group-hover:translate-x-1" />
      </span>
      <span className="mt-3 flex items-end justify-between gap-4 pr-1">
        <span className="text-4xl font-semibold tracking-tight">{children}</span>
        {trend}
      </span>
      <span className="mt-2 text-sm text-soft">{note}</span>
    </a>
  );
}
