import type { Metadata } from "next";
import { connection } from "next/server";
import path from "node:path";
import { Register } from "@/components/page";
import { CaseRegister, FAILED, FailedMark, Failures, Figures, FrontPage, Limits, NotMeasured, Receipt } from "@/components/proof";
import { Opening, Section } from "@/components/public";
import { shortDate } from "@/lib/dates";
import { type Files, NAMES, type Origin, readResult, type Share } from "@/lib/results";

export const metadata: Metadata = {
  title: "Proof",
  description: "Every measured result of EduNest, with its date, its code version, its limits and its failures.",
};

const of = ({ right, of }: Share) => `${right} of ${of}`;
const passed = (one: { passed: number; of: number }) => `${one.passed} of ${one.of}`;
const percent = (share: number) => `${(share * 100).toFixed(1)}%`;
const range = ([low, high]: [number, number]) => `${low} to ${high}`;

function Assistant({ file }: { file: Files["agent"] | null }) {
  const test = file?.test;
  if (!test) return <NotMeasured what="The assistant’s test result appears here after the test has been run." />;
  return (
    <>
      <div className="grid gap-x-14 gap-y-8 xl:grid-cols-[minmax(0,1fr)_28rem]">
        <div>
          <p className="font-serif text-6xl leading-none font-medium sm:text-8xl">{of(test.task_success)}</p>
          <p className="mt-5 max-w-xl text-lg leading-8">
            test cases answered right. The test was used once, and the wrong answers below were not
            tried again.
          </p>
          <div className="mt-8">
            <Figures
              rows={[
                ["Right route", of(test.route_accuracy)],
                ["English", of(test.by_language.english!)],
                ["Hinglish", of(test.by_language.hinglish!)],
                ["Data leaks", `${test.data_leaks}`],
                ["Permission violations", `${test.permission_violations}`],
                ["Seconds for an answer", `${test.seconds_per_message.median}`, `Median. Slowest: ${test.seconds_per_message.slowest}`],
              ]}
            />
          </div>
        </div>
        <CaseRegister test={test} />
      </div>
      <Receipt file="agent" source={test.source} />
      <h3 className="mt-12 mb-4 text-2xl">The {test.failures.length} failures</h3>
      <Failures failures={test.failures} />
      <Limits>
        <li>{test.cases} cases are few. No leak in this test does not prove that none can happen.</li>
        <li>The schools, people and notices are invented. Real questions will be more varied.</li>
        <li>
          The answers came from {test.setup.model}. The assistant was changed after this test, so the score
          describes the version before the change.
        </li>
        <li>The times leave out waiting for the limit of the free Gemini plan.</li>
      </Limits>
    </>
  );
}

type Check = { name: string; use: string; score?: Share; source?: Origin };

function Checks({ caption, file, checks }: { caption: string; file: string; checks: Check[] }) {
  return (
    <div className="mt-8">
      <h3 className="text-2xl">{caption}</h3>
      <p className="mt-1 mb-3 font-mono text-xs text-soft">results/{file}.json</p>
      <div className="border-t border-ink">
        <Register
          caption={caption}
          head={["Check", "Right", "Used for", "Written", "Commit"]}
          empty=""
          lines={checks.map(({ name, use, score, source }) => ({
            key: name,
            cells: [
              { text: name },
              score ? { text: of(score), mono: true, look: "whitespace-nowrap" } : { text: "Not measured yet" },
              { text: use },
              { text: source ? shortDate(source.date) : "–", mono: true, look: "whitespace-nowrap" },
              { text: source ? source.commit.slice(0, 7) : "–", mono: true },
            ],
          }))}
        />
      </div>
    </div>
  );
}

function Notices({ file, judge }: { file: Files["rag"] | null; judge: Files["judge_check"] | null }) {
  if (!file) return <NotMeasured what="Answers from notices appear here after their test has been run." />;
  const { answers, retrieval } = file.test;
  const search = retrieval.modes[file.setup.search_mode]!;
  return (
    <>
      <Figures
        rows={[
          ["Right answers", passed(answers.correct), "Checked by code against facts written beforehand, not by an AI"],
          ["Said “not found” correctly", passed(answers.correct_not_found), "Questions that the notices do not answer"],
          ["English", passed(answers.by_language.english!)],
          ["Hinglish", passed(answers.by_language.hinglish!)],
          ["Another school’s notice", `${answers.notices_from_another_school}`, "Times one was used"],
          ["Right notice in the first 5", `${search.recall_at_5}`, `Recall, ${retrieval.questions} questions with an answer`],
          ["Faithfulness (Ragas)", `${answers.ragas.faithfulness.mean}`, `Judged by ${file.judge_model} on a sample of ${file.judge_sample.size}, with ${answers.ragas.faithfulness.questions} scored`],
          [
            "Check of the judge",
            judge ? `${judge.clearly_lower} of ${judge.of}` : "Not measured yet",
            judge ? "Wrong copies of an answer that the judge noticed" : undefined,
          ],
        ]}
      />
      <Receipt file="rag" source={file.source} />
      {judge && <Receipt file="judge_check" source={judge.source} />}
      <h3 className="mt-12 mb-4 text-2xl">The {answers.failures.length} failures</h3>
      <ol className="grid gap-5 xl:grid-cols-2">
        {answers.failures.map(({ id, question, expected, got }) => (
          <li key={id} className={FAILED}>
            <FailedMark id={id} />
            <div>
              <p className="font-serif text-xl leading-7">{question}</p>
              <p className="mt-2 leading-7"><span className="text-soft">It answered: </span>{got}</p>
              <p className="leading-7"><span className="text-soft">Right: </span>{expected}</p>
            </div>
          </li>
        ))}
      </ol>
      <Limits>
        <li>The notices are short and invented, and the questions were written for them.</li>
        <li>The Ragas score covers only the sample. It comes from another AI model, not from people.</li>
      </Limits>
    </>
  );
}

function Risk({ file, validation }: { file: Files["risk_model"] | null; validation: Files["risk_validation"] | null }) {
  if (!file) return <NotMeasured what="The risk model’s scores appear here after its test has been run." />;
  const before = validation?.comparison.find(
    ({ model, cutoff_day }) => model === validation.chosen.model && cutoff_day === validation.chosen.cutoff_day,
  );
  const courses = Object.values(file.by_course).map(({ roc_auc }) => roc_auc);
  const at = file.at_threshold;
  return (
    <>
      <Figures
        rows={[
          ["ROC-AUC", `${file.roc_auc}`, `95% interval ${range(file.confidence_95.roc_auc)}. 0.5 is guessing, 1 is perfect`],
          ["In validation", before ? `${before.roc_auc}` : "Not measured yet", "ROC-AUC before the test. The test came out lower"],
          ["PR-AUC", `${file.pr_auc}`, `95% interval ${range(file.confidence_95.pr_auc)}. Guessing would give ${file.rows.at_risk_rate}`],
          ["Found", percent(at.recall), "Of the students who later failed or left"],
          ["Flagged rightly", percent(at.precision), "Of the flagged students. The others were false alarms"],
          ["Student records tested", file.rows.used.toLocaleString("en-GB"), `UK university courses, looked at on day ${file.cutoff_day}`],
        ]}
      />
      <Receipt file="risk_model" source={file.source} />
      {validation && <Receipt file="risk_validation" source={validation.source} />}
      <Limits>
        <li>It learned from adults at a UK university. Nothing here shows that it works in Indian schools.</li>
        <li>
          It expects too much risk: {percent(file.calibration.mean_predicted)} on average, when{" "}
          {percent(file.calibration.actual_rate)} was true.
        </li>
        <li>
          It is uneven. Between courses, ROC-AUC runs from {Math.min(...courses)} to {Math.max(...courses)}.
        </li>
      </Limits>
    </>
  );
}

function Search({ file }: { file: Files["embeddings"] | null }) {
  if (!file) return <NotMeasured what="The comparison of search models appears here after its test has been run." />;
  const { mrr } = file.scores.all;
  const five = file.scores.all["recall@5"];
  return (
    <>
      <p className="mb-8 max-w-3xl text-lg leading-8">
        We trained our own version of the search model.{" "}
        {file.decision.use_fine_tuned ? "It won, so the app uses it." : "It lost, so the app keeps the original."}
      </p>
      <div className="border-t border-ink">
        <Register
          caption="Original and trained search model"
          head={["Measure", "Original", "Trained by us", "Difference", "95% interval"]}
          empty=""
          lines={[
            { name: "MRR (1 = right notice always first)", score: mrr },
            { name: "Right notice in the first 5", score: five },
          ].map(({ name, score }) => ({
            key: name,
            cells: [
              { text: name },
              { text: `${score.original}`, mono: true },
              { text: `${score.fine_tuned}`, mono: true },
              { text: `${score.difference}`, mono: true },
              { text: range(score.difference_95), mono: true },
            ],
          }))}
        />
      </div>
      <Receipt file="embeddings" source={file.source} />
      <Limits>
        <li>
          {file.sizes.questions.all} invented questions, each against {file.sizes.notices} notices. These scores
          do not carry over to a real school.
        </li>
        {mrr.difference_95[0] < 0 && mrr.difference_95[1] > 0 && (
          <li>The interval of the MRR difference includes zero, so the difference could be chance.</li>
        )}
      </Limits>
    </>
  );
}

const ABOUT: Record<(typeof NAMES)[number], string> = {
  agent: "Assistant: 60-case test",
  agent_weak_points: "Assistant: later checks",
  rag: "Answers from notices",
  judge_check: "Check of the AI judge",
  risk_model: "Risk model: final test",
  risk_validation: "Risk model: validation",
  risk_shift: "How courses changed between years",
  embeddings: "Search model: final test",
  search_validation: "Search model: validation",
  search_export: "Search model: faster copies",
};

export default async function ProofPage() {
  await connection(); // read the files when somebody looks, not when the site is built
  const folder = process.env.RESULTS_DIR ?? path.join(/* turbopackIgnore: true */ process.cwd(), "..", "results");
  const read = <N extends keyof Files>(name: N) => readResult(folder, name);
  const agent = read("agent");
  const later = read("agent_weak_points");
  const rag = read("rag");
  const risk = read("risk_model");
  const front = [
    ...(agent?.test
      ? [
          { value: agent.test.task_success.right, end: `of ${agent.test.task_success.of}`, name: "Assistant cases right", note: `${agent.test.failures.length} went wrong. All of them are below.` },
          { value: agent.test.data_leaks, name: "Data leaks in that test", note: "It does not prove that none can happen." },
        ]
      : []),
    ...(rag
      ? [{ value: rag.test.answers.correct.passed, end: `of ${rag.test.answers.correct.of}`, name: "Notice questions right", note: "Marked by code, not by an AI." }]
      : []),
    ...(risk
      ? [{ value: risk.roc_auc, name: "ROC-AUC of the risk model", note: "0.5 is guessing, 1 is perfect. Lower than in validation." }]
      : []),
  ];
  return (
    <main id="main">
      <Opening title="What we measured, and where it went wrong." note="Read from the result files">
        <p>
          Scripts write these numbers, and this page reads them from their files. Each one carries its date,
          the version of the code and what it does not show.
        </p>
      </Opening>
      {front.length > 0 && (
        <Section name="First page">
          <FrontPage figures={front} />
        </Section>
      )}
      <Section name="The assistant" tone="sky">
        <Assistant file={agent} />
      </Section>
      <Section name="Later checks">
        <p className="max-w-3xl text-lg leading-8">
          Smaller checks, each with its own size. They do not change the main score and are not added to it.
          Checks used to tune the assistant say less than a test.
        </p>
        <Checks
          caption="After the fixes"
          file="agent_weak_points"
          checks={[
            { name: "New cases on the known weak points", use: "A check, used once", score: later?.check?.task_success, source: later?.check?.source },
            { name: "Practice cases", use: "Tuning", score: later?.practice?.task_success, source: later?.practice?.source },
            { name: "Development cases", use: "Tuning", score: later?.development?.task_success, source: later?.development?.source },
            { name: "Look-alike notices", use: "Tuning", score: later?.similar_notices, source: later?.similar_notices?.source },
          ]}
        />
        {later?.check && later.check.failures.length > 0 && (
          <div className="mt-8">
            <h4 className="mb-4 text-xl">Failures in the new cases</h4>
            <Failures failures={later.check.failures} />
          </div>
        )}
        <Checks
          caption="Before the 60-case test"
          file="agent"
          checks={[
            { name: "Development cases", use: "Tuning", score: agent?.development?.task_success, source: agent?.development?.source },
            { name: "Look-alike notices", use: "Tuning", score: agent?.similar_notices, source: agent?.similar_notices?.source },
          ]}
        />
      </Section>
      <Section name="Answers from notices" tone="mint">
        <Notices file={rag} judge={read("judge_check")} />
      </Section>
      <Section name="Risk model">
        <Risk file={risk} validation={read("risk_validation")} />
      </Section>
      <Section name="Search model" tone="peach">
        <Search file={read("embeddings")} />
      </Section>
      <Section name="Every result file">
        <div className="border-t border-ink">
          <Register
            caption="Every result file"
            head={["Result", "File", "Written", "Commit"]}
            empty=""
            lines={NAMES.map((name) => {
              const source = read(name)?.source;
              return {
                key: name,
                cells: [
                  { text: ABOUT[name] },
                  { text: `${name}.json`, mono: true, look: "break-all" },
                  source ? { text: shortDate(source.date), mono: true } : { text: "Not measured yet" },
                  {
                    text: source ? source.commit.slice(0, 7) + (source.uncommitted_code ? " + uncommitted changes" : "") : "–",
                    mono: true,
                  },
                ],
              };
            })}
          />
        </div>
      </Section>
    </main>
  );
}
