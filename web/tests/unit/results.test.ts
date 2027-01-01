import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { test } from "node:test";
import { caseNumber, isAboutRisk, NAMES, readResult } from "../../lib/results.ts";

const RESULTS = path.join(import.meta.dirname, "..", "..", "..", "results");

test("every result file has a date, a commit and a command", () => {
  for (const name of NAMES) {
    const source = readResult(RESULTS, name)?.source;
    assert.ok(source, name);
    assert.ok(Date.parse(source.date), name);
    assert.match(source.commit, /^[0-9a-f]{40}$/, name);
    assert.match(source.command, /^python -m /, name);
  }
});

test("a missing file is not measured, a damaged one is an error", () => {
  const folder = mkdtempSync(path.join(tmpdir(), "edunest-results-"));
  assert.equal(readResult(folder, "agent"), null);
  writeFileSync(path.join(folder, "agent.json"), '{"test": ');
  assert.throws(() => readResult(folder, "agent"), SyntaxError);
});

test("failed cases are placed by number, and risk cases are not quoted", () => {
  const { failures, cases } = readResult(RESULTS, "agent")!.test!;
  assert.deepEqual(failures.map(({ id }) => caseNumber(id)), [19, 20, 29, 33, 34]);
  assert.equal(cases, 60);
  assert.deepEqual(failures.filter(isAboutRisk).map(({ id }) => id), ["t34"]);
});
