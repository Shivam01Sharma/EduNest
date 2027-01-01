import { readFileSync } from "node:fs";
import path from "node:path";

/** Where a number comes from. Every result file has it, and so has each part of one. */
export type Origin = { date: string; commit: string; uncommitted_code: boolean; command: string };
export type Share = { right: number; of: number };
export type Failure = {
  id: string;
  asker: string;
  messages: string[];
  routes: string[];
  failed_checks: string[];
  expected: string[];
  answer: string;
};
export type Cases = {
  source: Origin;
  setup: { model: string };
  cases: number;
  messages: number;
  route_accuracy: Share;
  task_success: Share;
  data_leaks: number;
  permission_violations: number;
  by_language: Record<string, Share>;
  seconds_per_message: { median: number; p95: number; slowest: number };
  model_calls_per_message: { mean: number; highest: number };
  answers_replaced_by_checks: number;
  failures: Failure[];
};
export type Similar = Share & { source: Origin };
type Checks = { source: Origin; development?: Cases; similar_notices?: Similar };
type Passed = { passed: number; of: number };
type Scores = { original: number; fine_tuned: number; difference: number; difference_95: [number, number] };

/** The parts of each result file that the Proof page shows. */
export type Files = {
  agent: Checks & { test?: Cases };
  agent_weak_points: Checks & { practice?: Cases; check?: Cases };
  rag: {
    source: Origin;
    answer_model: string;
    judge_model: string;
    judge_sample: { size: number };
    notes: string[];
    test: {
      retrieval: { questions: number; modes: Record<string, { recall_at_5: number; mrr_at_10: number }> };
      answers: {
        questions: number;
        correct: Passed;
        correct_not_found: Passed;
        by_language: Record<string, Passed>;
        notices_from_another_school: number;
        ragas: Record<"faithfulness" | "answer_relevancy" | "context_precision", { mean: number; questions: number }>;
        failures: { id: string; question: string; expected: string; got: string }[];
      };
    };
    setup: { search_mode: string };
  };
  judge_check: { source: Origin; clearly_lower: number; of: number; rule: string };
  risk_model: {
    source: Origin;
    model_version: string;
    cutoff_day: number;
    rows: { used: number; at_risk_rate: number };
    roc_auc: number;
    pr_auc: number;
    confidence_95: { roc_auc: [number, number]; pr_auc: [number, number] };
    at_threshold: { threshold: number; precision: number; recall: number; false_positive_rate: number };
    calibration: { mean_predicted: number; actual_rate: number };
    by_course: Record<string, { n: number; roc_auc: number }>;
  };
  risk_validation: {
    source: Origin;
    comparison: { cutoff_day: number; model: string; roc_auc: number }[];
    chosen: { model: string; cutoff_day: number };
  };
  risk_shift: { source: Origin };
  embeddings: {
    source: Origin;
    sizes: { notices: number; questions: { all: number } };
    scores: { all: Record<"recall@1" | "recall@5" | "mrr", Scores> };
    decision: { use_fine_tuned: boolean };
    limits: string[];
  };
  search_validation: { source: Origin };
  search_export: { source: Origin };
};
export type Name = keyof Files;

export const NAMES: Name[] = [
  "agent",
  "agent_weak_points",
  "rag",
  "judge_check",
  "risk_model",
  "risk_validation",
  "risk_shift",
  "embeddings",
  "search_validation",
  "search_export",
];

/** One result file, or null if it has not been written. A damaged file is an error, not "missing". */
export function readResult<N extends Name>(folder: string, name: N): Files[N] | null {
  let text: string;
  try {
    text = readFileSync(path.join(/* turbopackIgnore: true */ folder, `${name}.json`), "utf8");
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") return null;
    throw error;
  }
  return JSON.parse(text) as Files[N];
}

/** The number of a case in its own list: "t19" is 19. */
export const caseNumber = (id: string) => Number(id.replace(/\D/g, ""));

/** Risk scores are for staff only. This page is public, so a case about risk is not quoted. */
export const isAboutRisk = (failure: Failure) => failure.routes.includes("risk");
