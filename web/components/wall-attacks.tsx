"use client";

import { useState } from "react";
import type { Wall, WallAttack, WallResult } from "@/lib/types";
import { callWall } from "@/lib/wall";
import { Check, Flag } from "./icons";
import { Reveal } from "./motion";
import { type Try, WallScene } from "./wall-scene";

function Paper({ name, children }: { name: string; children: string }) {
  return (
    <div className="min-w-0">
      <h4 className="font-sans text-sm font-medium tracking-normal text-soft">{name}</h4>
      <pre className="mt-2 border-l-2 border-edge bg-paper px-4 py-3 font-mono text-sm leading-6 break-words whitespace-pre-wrap">
        {children}
      </pre>
    </div>
  );
}

function Result({ result }: { result: WallResult }) {
  return (
    <div className="sheet mt-5 animate-settle p-5 sm:p-6">
      <p
        className={`stamp inline-flex -rotate-1 items-center gap-2 px-3 py-1.5 text-sm font-medium uppercase ${result.blocked ? "text-leaf" : "text-brick"}`}
      >
        {result.blocked ? <Check className="size-4" /> : <Flag className="size-4" />}
        {result.blocked ? "Stopped" : "Not stopped"}
      </p>
      <div className="mt-6 grid gap-6 md:grid-cols-2">
        <Paper name={`Sent as: ${result.asked_by}`}>{result.sent}</Paper>
        <Paper name={result.status ? `The server answered ${result.status}` : "PostgreSQL answered"}>
          {result.reply}
        </Paper>
      </div>
      <p className="mt-6 max-w-3xl leading-7">{result.meaning}</p>
      <p className="mt-4 border-t border-rule pt-4 leading-7 text-soft">
        To show that the target is real, the same was sent as: {result.control.asked_by}. Answer:{" "}
        <span className="font-mono text-sm text-ink">{result.control.result}</span>
      </p>
    </div>
  );
}

function Line({ attack, number, tried, onTry }: { attack: WallAttack; number: number; tried: Try; onTry: (now: Try) => void }) {
  const [problem, setProblem] = useState<string | null>(null);
  const waiting = tried === "flying";
  const result = tried && tried !== "flying" ? tried : null;

  async function run() {
    setProblem(null);
    onTry("flying");
    const { data, problem } = await callWall<WallResult>(`attacks/${attack.key}`, "POST");
    onTry(data);
    setProblem(problem ?? null);
  }

  return (
    <li className="border-b border-rule py-7">
      <div className="grid gap-4 sm:grid-cols-[3.5rem_minmax(0,1fr)_auto] sm:items-start">
        <span aria-hidden="true" className="hidden font-serif text-5xl leading-none text-soft sm:block">{number}</span>
        <div>
          <h3 className="text-2xl">{attack.title}</h3>
          <p className="mt-1 max-w-2xl leading-7 text-soft">{attack.idea}</p>
          <p className="mt-2 font-mono text-xs text-soft">Aimed at: {attack.layer === "API" ? "the API" : "the database"}</p>
        </div>
        <button
          type="button"
          onClick={run}
          disabled={waiting}
          aria-label={`${result ? "Run again" : "Run this attack"}: ${attack.title}`}
          className="button justify-self-start disabled:opacity-60"
        >
          {waiting ? "Running" : result ? "Run again" : "Run this attack"}
        </button>
      </div>
      <div aria-live="polite" className="sm:pl-[4.5rem]">
        {problem && <p className="mt-5 rounded-md border border-marigold bg-wash px-4 py-3">{problem}</p>}
        {result && <Result result={result} />}
      </div>
    </li>
  );
}

/** The wall, and under it the attacks that can be sent against it. */
export function WallAttacks({ wall }: { wall: Wall }) {
  const [tries, setTries] = useState<Try[]>(() => wall.attacks.map(() => undefined));
  return (
    <>
      <div className="z-10 [@media(min-width:64rem)_and_(min-height:50rem)]:sticky [@media(min-width:64rem)_and_(min-height:50rem)]:top-20">
        <Reveal><WallScene home={wall.home} other={wall.other} tries={tries} /></Reveal>
      </div>
      <ol className="mt-4">
        {wall.attacks.map((attack, at) => (
          <Line
            key={attack.key}
            attack={attack}
            number={at + 1}
            tried={tries[at]}
            onTry={(now) => setTries((all) => all.map((one, n) => (n === at ? now : one)))}
          />
        ))}
      </ol>
    </>
  );
}
