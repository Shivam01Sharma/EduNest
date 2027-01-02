"use client";

import { useRef, useState } from "react";
import { shortDate } from "@/lib/dates";
import type { School, Wall, WallAnswer, WallNotice } from "@/lib/types";
import { callWall } from "@/lib/wall";
import { Glider } from "./motion";

function Side({ school, notice, band }: { school: School; notice: WallNotice | null; band: string }) {
  return (
    <article className="min-w-0 bg-sheet">
      <div data-cloth={band} className="bg-(--cloth) px-5 py-4 text-white sm:px-7">
        <h3 className="text-2xl">{school.name}</h3>
        <p>{school.city}</p>
      </div>
      {notice ? (
        <div className="px-5 py-6 sm:px-7">
          <p className="font-medium">{notice.title}</p>
          <p className="mt-1 font-mono text-xs text-soft">Published {shortDate(notice.published_on)}</p>
          <p className="mt-4 text-lg leading-8">
            {notice.sentences.map(({ text, differs }) => (
              <span key={text}>
                {differs ? (
                  <mark className="bg-wash px-0.5 text-ink underline decoration-marigold decoration-2 underline-offset-4">
                    {text}
                  </mark>
                ) : (
                  text
                )}{" "}
              </span>
            ))}
          </p>
        </div>
      ) : (
        <p className="px-5 py-6 text-soft sm:px-7">This school has no notice about it.</p>
      )}
    </article>
  );
}

/** One question, asked in both schools at the same moment. */
export function WallQuestion({ wall, first }: { wall: Wall; first: WallAnswer | null }) {
  const [chosen, setChosen] = useState(wall.questions[0]!.key);
  const [answer, setAnswer] = useState(first);
  const [problem, setProblem] = useState(first ? null : "The schools did not answer. Choose a question to try again.");
  const [waiting, setWaiting] = useState(false);
  const latest = useRef(0);

  async function choose(key: string) {
    const turn = ++latest.current;
    setChosen(key);
    setWaiting(true);
    const { data, problem } = await callWall<WallAnswer>(`questions/${key}`);
    if (turn !== latest.current) return;
    setWaiting(false);
    setAnswer(data ?? null);
    setProblem(problem ?? null);
  }

  return (
    <div>
      <fieldset>
        <legend className="pb-3 font-medium">Choose a question for both schools</legend>
        <div className="sheet relative overflow-hidden">
          <Glider className="bg-royal" />
        {wall.questions.map(({ key, text }) => (
          <label
            key={key}
            className="relative flex min-h-11 cursor-pointer items-center border-b border-rule px-4 py-2.5 transition-colors last:border-0 hover:bg-wash has-checked:bg-royal has-checked:text-white in-data-glides:has-checked:bg-transparent has-focus-visible:outline-3 has-focus-visible:-outline-offset-3 has-focus-visible:outline-marigold"
          >
            <input
              type="radio"
              name="wall-question"
              className="sr-only"
              checked={chosen === key}
              onChange={() => choose(key)}
            />
            {text}
          </label>
        ))}
        </div>
      </fieldset>
      <p role="status" className="min-h-14 py-4 text-soft">
        {waiting ? "Searching both schools" : problem}
      </p>
      {answer && (
        <div
          data-testid="both-schools"
          aria-busy={waiting}
          className={`sheet grid overflow-hidden md:grid-cols-[minmax(0,1fr)_1.25rem_minmax(0,1fr)] ${waiting ? "opacity-60" : ""}`}
        >
          <Side school={wall.home} notice={answer.home} band="1" />
          <div aria-hidden="true" className="wall h-5 md:h-auto" />
          <Side school={wall.other} notice={answer.other} band="2" />
        </div>
      )}
      <p className="mt-4 max-w-3xl leading-7 text-soft">
        The marked sentences are not the same in the other school. Each side is a live search as a parent
        of that school. No AI model writes here: you read the notice itself.
      </p>
    </div>
  );
}
