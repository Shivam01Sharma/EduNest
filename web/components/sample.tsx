"use client";

import { useState } from "react";
import type { Notice, Outcome, Role, Route, Source, ToolUse } from "@/lib/types";
import { RecordCard } from "./record-card";
import { RouteRibbon } from "./route-ribbon";
import { SourceStamp } from "./source-stamp";

export type SavedSample = {
  id: string;
  label: string;
  school: string;
  asker: Role;
  question: string;
  routes: Route[];
  outcome: Outcome;
  answer: string;
  tools: ToolUse[];
  sources: Source[];
  notices: Notice[];
};

/** Real saved answers. Choosing a question shows its answer as it was given. */
export function Sample({ samples, saved }: { samples: SavedSample[]; saved: string }) {
  const [chosen, setChosen] = useState(samples[0]!);
  return (
    <div className="border border-rule bg-sheet shadow-[0_1px_0_var(--rule),0_18px_40px_-28px_rgb(20_33_61/0.5)]">
      <fieldset className="border-b border-rule">
        <legend className="sr-only">Choose a question</legend>
        {samples.map((sample) => (
          <label
            key={sample.id}
            className="flex min-h-11 cursor-pointer items-baseline gap-3 border-b border-rule px-4 py-2.5 text-sm last:border-0 hover:bg-wash has-checked:bg-ink has-checked:text-paper has-focus-visible:outline-3 has-focus-visible:-outline-offset-3 has-focus-visible:outline-marigold sm:px-6"
          >
            <input
              type="radio"
              name="sample"
              className="sr-only"
              checked={sample.id === chosen.id}
              onChange={() => setChosen(sample)}
            />
            <span className="w-16 shrink-0 font-mono text-xs capitalize">{sample.asker}</span>
            <span className="font-medium">{sample.question}</span>
          </label>
        ))}
      </fieldset>
      <div key={chosen.id} aria-live="polite" className="animate-settle px-4 py-6 sm:min-h-80 sm:px-6">
        <RouteRibbon routes={chosen.routes} role={chosen.asker} />
        <p className="mt-5 font-serif text-xl leading-8 sm:text-2xl sm:leading-9">{chosen.answer}</p>
        {chosen.sources.length > 0 && (
          <div className="mt-5 flex flex-wrap gap-4">
            {chosen.sources.map((source) => (
              <SourceStamp
                key={source.start}
                source={source}
                notice={chosen.notices.find((notice) => notice.id === source.notice_id)}
              />
            ))}
          </div>
        )}
        <div className="mt-6">
          {chosen.tools.map((use, at) => (
            <RecordCard key={at} use={use} open={use.tool === "student_risk"} />
          ))}
        </div>
      </div>
      <p className="border-t border-rule px-4 py-3 font-mono text-xs leading-5 text-soft sm:px-6">
        Saved answers from the test run of {saved}, unchanged. {chosen.school}, fictional.
      </p>
    </div>
  );
}
