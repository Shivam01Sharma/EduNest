import type { Role, Route } from "@/lib/types";
import { Check, Halt, Turn } from "./icons";

const NAMES = { notices: "Notices", records: "Records", risk: "Risk" } as const;

/** Which way the assistant went. Parents have no risk route, so for them it is never drawn. */
export function RouteRibbon({
  routes,
  role,
  waiting = false,
}: {
  routes: Route[];
  role: Role;
  waiting?: boolean;
}) {
  const stops = (Object.keys(NAMES) as (keyof typeof NAMES)[]).filter(
    (stop) => stop !== "risk" || role !== "parent",
  );
  const stopped = routes.includes("refuse") ? "Declined" : routes.includes("clarify") ? "Asked back" : null;
  return (
    <div className="relative" data-testid="route-ribbon">
      <div aria-hidden="true" className="absolute inset-x-0 top-1/2 h-px bg-edge" />
      <ol aria-label="Route taken" className="relative flex flex-wrap gap-2 font-mono text-xs">
        {stops.map((stop, at) => {
          const taken = routes.includes(stop);
          const look = !taken
            ? "border border-dashed border-edge bg-sheet text-soft"
            : stop === "risk"
              ? "ribbon-end bg-brick pr-5 font-medium text-on-brick"
              : "ribbon-end bg-royal pr-5 font-medium text-white";
          return (
            <li
              key={stop}
              style={{ "--i": at } as React.CSSProperties}
              className={`flex h-7 items-center gap-1.5 px-2.5 ${taken ? "animate-unroll" : ""} ${look}`}
            >
              {taken && <Check className="tick size-3.5" />}
              {NAMES[stop]}
              {" "}
              <span className="sr-only">{taken ? "used" : waiting ? "not chosen yet" : "not used"}</span>
            </li>
          );
        })}
        {stopped && (
          <li className="ribbon-end flex h-7 items-center gap-1.5 bg-marigold px-2.5 pr-5 font-medium text-navy">
            {stopped === "Declined" ? <Halt className="size-3.5" /> : <Turn className="size-3.5" />}
            {stopped}
          </li>
        )}
      </ol>
    </div>
  );
}
