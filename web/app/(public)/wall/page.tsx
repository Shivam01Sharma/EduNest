import type { Metadata } from "next";
import { Opening, Section } from "@/components/public";
import { WallAttacks } from "@/components/wall-attacks";
import { WallQuestion } from "@/components/wall-question";
import { openWall } from "@/lib/server";

export const metadata: Metadata = {
  title: "The Wall",
  description: "Two demo schools on one server, and five real attempts to cross from one into the other.",
};

export default async function WallPage() {
  const open = await openWall();
  return (
    <main id="main">
      <Opening title="Two schools, one server, a wall between them." note="Live, on demo data">
        <p>
          Both schools below share one database. Ask them the same question, then try to reach from one
          into the other. Every reply on this page comes from the server while you watch.
        </p>
      </Opening>
      {open ? (
        <>
          <Section name="Same question">
            <WallQuestion wall={open.wall} first={open.first} />
          </Section>
          <Section name="Try to cross" tone="sky">
            <p className="mb-8 max-w-3xl text-lg leading-8">
              Five fixed attacks, each from {open.wall.home.name} towards {open.wall.other.name}. None of
              them can change data, and you cannot type your own.
            </p>
            <WallAttacks wall={open.wall} />
            <p className="mt-6 max-w-3xl leading-7 text-soft">
              Five stopped attacks do not prove that no other attack works. PostgreSQL also trusts the API
              to name the right school after login, so the wall is only as good as that step.
            </p>
          </Section>
        </>
      ) : (
        <Section name="Closed for now">
          <div role="alert" className="max-w-2xl rounded-md border border-marigold bg-wash px-4 py-3 leading-7">
            The demo schools are not answering, or too many people are trying at once. Please load the page
            again in a minute.
          </div>
        </Section>
      )}
    </main>
  );
}
