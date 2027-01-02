import Link from "next/link";
import { Glider } from "./motion";

/**
 * The frame of a school page: a band in the colour of this login with the title and one line about
 * it, then the contents. `top` is a short line above the title, `mark` stands beside it, `art` is
 * a drawing on the right of the band and `tabs` close it.
 */
export function Page({
  title,
  intro,
  top,
  mark,
  art,
  tabs,
  children,
}: {
  title: string;
  intro?: React.ReactNode;
  top?: React.ReactNode;
  mark?: React.ReactNode;
  art?: React.ReactNode;
  tabs?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <main id="main" className="min-w-0">
      <div className="relative overflow-hidden bg-linear-to-b from-accent-wash to-paper px-5 sm:px-10">
        {art && <div aria-hidden="true" className="pointer-events-none absolute right-0 bottom-0 hidden xl:block">{art}</div>}
        <div className={`relative max-w-6xl pt-8 lg:pt-10 ${tabs ? "" : "pb-8"}`}>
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

const gray = "rounded bg-rule motion-safe:animate-pulse";
const SHAPES = {
  lines: (
    <div className="sheet px-5">
      {[1, 2, 3, 4, 5].map((line) => (
        <div key={line} className="flex h-14 items-center border-b border-rule last:border-0">
          <div className={`h-4 w-56 max-w-1/2 ${gray}`} />
        </div>
      ))}
    </div>
  ),
  glance: (
    <div className="space-y-8">
      <div className="sheet flex h-64 items-center gap-10 p-6">
        <div className={`size-36 shrink-0 !rounded-full ${gray}`} />
        <div className="grow space-y-4">{[1, 2, 3, 4].map((line) => <div key={line} className={`h-3 ${gray}`} />)}</div>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{[1, 2, 3, 4].map((tile) => <div key={tile} className="sheet h-32 p-5"><div className={`h-8 w-20 ${gray}`} /></div>)}</div>
    </div>
  ),
  books: <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">{[1, 2, 3, 4].map((book) => <div key={book} className={`h-64 ${gray}`} />)}</div>,
  board: (
    <div className="felt grid gap-6 rounded-lg p-6 sm:grid-cols-2 lg:grid-cols-3">
      {[1, 2, 3, 4, 5].map((sheet) => <div key={sheet} className={`sheet h-44 p-5 first:sm:col-span-2`}><div className={`h-5 w-2/3 ${gray}`} /></div>)}
    </div>
  ),
};

/** The page while it is being read, in the shape that it will have. */
export function Waiting({ title, doing, shape = "lines" }: { title: string; doing: string; shape?: keyof typeof SHAPES }) {
  return (
    <Page title={title} intro={<p role="status" data-testid="waiting" className="text-soft">{doing}</p>}>
      <div aria-hidden="true">{SHAPES[shape]}</div>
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

/** `node` replaces the words, for example with a button. `text` is still needed for the phone. */
type Cell = { text: string; node?: React.ReactNode; mono?: boolean; look?: string };
/** `look` marks a whole line, for example one that has just been added. */
export type Line = { key: number | string; number?: number | string; look?: string; cells: Cell[] };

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
        {lines.map(({ key, number, look = "", cells }) => (
          <tr key={key} className={`border-b border-rule align-top ${look}`}>
            {numbers && <td className={`py-3.5 text-soft ${margin}`}>{number}</td>}
            {cells.map((cell, at) => (
              <td
                key={at}
                className={`py-3 pr-5 leading-6 ${at ? "max-sm:hidden" : "font-medium"} ${numbers && !at ? "pl-4 sm:pl-6" : ""} ${cell.mono ? "font-mono text-sm" : ""} ${cell.look ?? ""}`}
              >
                {cell.node ?? cell.text}
                {at === 0 && (
                  <dl className="mt-1 flex flex-wrap gap-x-5 gap-y-0.5 text-sm font-normal sm:hidden">
                    {cells.slice(1).map((other, n) => (
                      <div key={n} className="flex min-w-0 gap-2">
                        <dt className="shrink-0 text-soft">{head[n + 1]}</dt>
                        <dd className={`min-w-0 break-words ${other.look ?? ""}`}>{other.node ?? other.text}</dd>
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
