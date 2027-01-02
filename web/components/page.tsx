import Link from "next/link";
import { Glider } from "./motion";

/**
 * The frame of a school page: a band in the colour of this login with the title and one line about
 * it, then the contents. `top` is a short line above the title, `mark` stands beside it and `tabs`
 * close the band.
 */
export function Page({
  title,
  intro,
  top,
  mark,
  tabs,
  children,
}: {
  title: string;
  intro?: React.ReactNode;
  top?: React.ReactNode;
  mark?: React.ReactNode;
  tabs?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <main id="main" className="min-w-0">
      <div className="border-b border-rule bg-accent-wash px-5 sm:px-10">
        <div className={`max-w-6xl pt-8 lg:pt-10 ${tabs ? "" : "pb-8"}`}>
          {top && <p className="mb-2 font-mono text-sm text-soft">{top}</p>}
          <div className="flex items-center gap-4">
            <h1 className="text-4xl sm:text-5xl">{title}</h1>
            {mark}
          </div>
          {intro && <div className="mt-3 max-w-2xl text-lg leading-8">{intro}</div>}
          {tabs}
        </div>
      </div>
      <div className="animate-arrive px-5 pt-8 pb-16 sm:px-10">
        <div className="max-w-6xl">{children}</div>
      </div>
    </main>
  );
}

export function Waiting({ title, doing }: { title: string; doing: string }) {
  return (
    <Page title={title} intro={<p role="status" data-testid="waiting" className="text-soft">{doing}</p>}>
      <div aria-hidden="true" className="sheet px-5">
        {[1, 2, 3, 4, 5].map((line) => (
          <div key={line} className="flex h-14 items-center border-b border-rule last:border-0">
            <div className="h-4 w-56 max-w-1/2 rounded bg-rule" />
          </div>
        ))}
      </div>
    </Page>
  );
}

/** Index tabs that are links, so they work without JavaScript and can be bookmarked. */
export function Tabs({
  label,
  tabs,
}: {
  label: string;
  tabs: { href: string; name: string; chosen: boolean }[];
}) {
  return (
    <nav aria-label={label} className="relative mt-6 flex flex-wrap gap-x-1 max-sm:pb-4">
      <Glider className="rounded-md bg-accent sm:rounded-b-none" />
      {tabs.map(({ href, name, chosen }) => (
        <Link
          key={href}
          href={href}
          scroll={false}
          aria-current={chosen ? "true" : undefined}
          className="relative flex min-h-11 items-center rounded-md px-4 sm:rounded-b-none font-medium transition-colors hover:bg-accent/10 aria-[current=true]:bg-accent aria-[current=true]:text-sheet in-data-glides:aria-[current=true]:bg-transparent"
        >
          {name}
        </Link>
      ))}
    </nav>
  );
}

type Cell = { text: string; mono?: boolean; look?: string };
export type Line = { key: number | string; number?: number | string; cells: Cell[] };

/**
 * A page of the register. The number stands left of the red line. On a phone the other columns move
 * under the first one, so nothing is hidden off the side.
 */
export function Register({
  caption,
  numbers,
  head,
  lines,
  empty,
}: {
  caption: string;
  numbers?: string;
  head: string[];
  lines: Line[];
  empty: string;
}) {
  if (lines.length === 0) return <p className="border-b border-rule py-10 text-soft">{empty}</p>;
  const margin = "w-14 border-r-2 border-margin pr-3 text-right font-mono text-sm sm:w-18 sm:pr-4";
  return (
    <table className="w-full text-left">
      <caption className="sr-only">{caption}</caption>
      <thead>
        <tr className="border-b border-rule text-sm text-soft">
          {numbers && <th scope="col" className={`py-3 font-normal ${margin}`}>{numbers}</th>}
          {head.map((name, at) => (
            <th
              key={name}
              scope="col"
              className={`py-3 pr-5 font-medium ${at ? "max-sm:hidden" : ""} ${numbers && !at ? "pl-4 sm:pl-6" : ""}`}
            >
              {name}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {lines.map(({ key, number, cells }) => (
          <tr key={key} className="border-b border-rule align-top">
            {numbers && <td className={`py-3.5 text-soft ${margin}`}>{number}</td>}
            {cells.map((cell, at) => (
              <td
                key={at}
                className={`py-3 pr-5 leading-6 ${at ? "max-sm:hidden" : "font-medium"} ${numbers && !at ? "pl-4 sm:pl-6" : ""} ${cell.mono ? "font-mono text-sm" : ""} ${cell.look ?? ""}`}
              >
                {cell.text}
                {at === 0 && (
                  <dl className="mt-1 flex flex-wrap gap-x-5 gap-y-0.5 text-sm font-normal sm:hidden">
                    {cells.slice(1).map((other, n) => (
                      <div key={n} className="flex min-w-0 gap-2">
                        <dt className="shrink-0 text-soft">{head[n + 1]}</dt>
                        <dd className={`min-w-0 break-words ${other.look ?? ""}`}>{other.text}</dd>
                      </div>
                    ))}
                  </dl>
                )}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
