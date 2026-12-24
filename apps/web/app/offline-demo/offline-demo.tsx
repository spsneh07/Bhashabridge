"use client";

import { useCallback, useEffect, useState } from "react";
import type { ReactNode } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, ChevronDown } from "lucide-react";
import examples from "../../../../docs/insights-examples.json";
import { SourceTrace } from "../learn/check/results";
import { feedback } from "../learn/check/feedback";
import { Button, Feedback } from "../ui";
import InsightsView, { parseInsights } from "../learn/insights/view";
import type { CompleteInsights } from "../learn/insights/contracts";
import "./offline-demo.css";

const LABEL = "OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT";
const OUTCOMES = [
  "UNDERSTANDING_DEMONSTRATED",
  "LIKELY_LANGUAGE_GAP",
  "POSSIBLE_CONCEPT_GAP",
  "POSSIBLE_MIXED_GAP",
  "INCONCLUSIVE",
] as const;
const SCORES = [0, 1, 2, null] as const;

const parsedInsights = parseInsights(examples.complete);
if (parsedInsights.state !== "complete")
  throw new Error("offline_demo_fixture_incomplete");
const insights: CompleteInsights = parsedInsights;

type OfflineAttempt = {
  prompt: string;
  responses: { application: string; terminology: string };
  finding: {
    concept: { score: 0 | 1 | 2 | null; misconception: string | null };
    terminology: { score: 0 | 1 | 2 | null };
    outcome: (typeof OUTCOMES)[number];
    intervention: string;
    provider: "synthetic-lookup";
  };
};
type OfflineDemoData = {
  label: typeof LABEL;
  topic: "osmosis";
  source: { id: string; title: string; page: number; quote: string };
  bridgecheck: OfflineAttempt;
  bridgeback: OfflineAttempt;
  intervention: {
    choice: "both";
    format: "story";
    completed: string[];
  };
};
type Stage = "bridgecheck" | "intervention" | "bridgeback" | "insights";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isScore(value: unknown): value is 0 | 1 | 2 | null {
  return SCORES.includes(value as (typeof SCORES)[number]);
}

function parseAttempt(value: unknown): OfflineAttempt {
  if (!isRecord(value) || typeof value.prompt !== "string")
    throw new Error("offline_demo_invalid");
  const responses = value.responses;
  const finding = value.finding;
  if (
    !isRecord(responses) ||
    typeof responses.application !== "string" ||
    typeof responses.terminology !== "string" ||
    !isRecord(finding) ||
    !isRecord(finding.concept) ||
    !isRecord(finding.terminology) ||
    !isScore(finding.concept.score) ||
    !isScore(finding.terminology.score) ||
    (finding.concept.misconception !== null &&
      typeof finding.concept.misconception !== "string") ||
    typeof finding.outcome !== "string" ||
    !OUTCOMES.includes(finding.outcome as (typeof OUTCOMES)[number]) ||
    typeof finding.intervention !== "string" ||
    finding.provider !== "synthetic-lookup"
  )
    throw new Error("offline_demo_invalid");
  return {
    prompt: value.prompt,
    responses: {
      application: responses.application,
      terminology: responses.terminology,
    },
    finding: {
      concept: {
        score: finding.concept.score,
        misconception: finding.concept.misconception,
      },
      terminology: { score: finding.terminology.score },
      outcome: finding.outcome as (typeof OUTCOMES)[number],
      intervention: finding.intervention,
      provider: "synthetic-lookup",
    },
  };
}

function parseDemo(value: unknown): OfflineDemoData {
  if (
    !isRecord(value) ||
    value.label !== LABEL ||
    value.topic !== "osmosis" ||
    !isRecord(value.source) ||
    typeof value.source.id !== "string" ||
    typeof value.source.title !== "string" ||
    value.source.page !== 1 ||
    typeof value.source.quote !== "string" ||
    !isRecord(value.intervention) ||
    value.intervention.choice !== "both" ||
    value.intervention.format !== "story" ||
    !Array.isArray(value.intervention.completed) ||
    !value.intervention.completed.every((item) => typeof item === "string")
  )
    throw new Error("offline_demo_invalid");
  const bridgecheck = parseAttempt(value.bridgecheck);
  const bridgeback = parseAttempt(value.bridgeback);
  if (
    bridgecheck.responses.application !== insights.baseline.applicationEvidence?.response ||
    bridgecheck.responses.terminology !== insights.baseline.terminologyEvidence?.response ||
    bridgeback.responses.application !== insights.reassessment.applicationEvidence?.response ||
    bridgeback.responses.terminology !== insights.reassessment.terminologyEvidence?.response ||
    bridgecheck.finding.concept.score !== insights.baseline.concept ||
    bridgecheck.finding.terminology.score !== insights.baseline.terminology ||
    bridgecheck.finding.outcome !== insights.baseline.outcome ||
    bridgeback.finding.concept.score !== insights.reassessment.concept ||
    bridgeback.finding.terminology.score !== insights.reassessment.terminology ||
    bridgeback.finding.outcome !== insights.reassessment.outcome
  )
    throw new Error("offline_demo_fixture_mismatch");
  return {
    label: LABEL,
    topic: "osmosis",
    source: {
      id: value.source.id,
      title: value.source.title,
      page: 1,
      quote: value.source.quote,
    },
    bridgecheck,
    bridgeback,
    intervention: {
      choice: "both",
      format: "story",
      completed: value.intervention.completed,
    },
  };
}

function AttemptCard({
  title,
  attempt,
  source,
}: {
  title: string;
  attempt: OfflineAttempt;
  source: OfflineDemoData["source"];
}) {
  const { outcomes, levels } = feedback("en");
  const outcomeLabel =
    attempt.finding.outcome === "UNDERSTANDING_DEMONSTRATED"
      ? "The synthetic response fits the idea and its English term."
      : outcomes[attempt.finding.outcome];
  const outcomeTitle =
    attempt.finding.outcome === "UNDERSTANDING_DEMONSTRATED"
      ? "Understanding demonstrated"
      : attempt.finding.outcome === "POSSIBLE_MIXED_GAP"
        ? "Possible mixed gap"
        : attempt.finding.outcome === "POSSIBLE_CONCEPT_GAP"
          ? "Possible concept gap"
          : attempt.finding.outcome === "LIKELY_LANGUAGE_GAP"
            ? "Likely language gap"
            : "Inconclusive";
  return (
    <section className="panel space-y-4">
      <h2>{title}</h2>
      <p className="prompt">{attempt.prompt}</p>
      <div className="grid gap-4 md:grid-cols-2">
        {(
          [
            ["Conceptual reasoning", attempt.responses.application, attempt.finding.concept.score],
            ["English terminology", attempt.responses.terminology, attempt.finding.terminology.score],
          ] as const
        ).map(([axis, response, score]) => (
          <article className="panel" key={axis}>
            <h3>{axis}</h3>
            <small>Synthetic learner response</small>
            <blockquote dir="auto">{response}</blockquote>
            <p className={"offline-score" + (score === null ? " is-unknown" : ` score-${score}`)}>
              <strong>{score === null ? "Not scored" : `${score} / 2`}</strong>
              <span>{levels[score ?? 3]}</span>
            </p>
          </article>
        ))}
      </div>
      <div className="offline-outcome" aria-label="Synthetic diagnostic outcome">
        <span>Diagnostic outcome</span>
        <strong>{outcomeTitle}</strong>
        <p>{outcomeLabel}</p>
      </div>
      <SourceTrace
        language="en"
        title={source.title}
        page={source.page}
        source={{ id: source.id, quote: source.quote, term: "osmosis" }}
        provenance="bhashabridge_demo"
      />
      <small>Fixed synthetic answer · not an individual learner assessment</small>
    </section>
  );
}

type LessonControl = "definition" | "worked" | "terms";

function OfflineLesson({
  source,
}: {
  source: OfflineDemoData["source"];
}) {
  const [open, setOpen] = useState<Record<LessonControl, boolean>>({
    definition: false,
    worked: true,
    terms: false,
  });
  const sections: {
    id: LessonControl;
    title: string;
    content: ReactNode;
  }[] = [
    {
      id: "definition",
      title: "Definition",
      content: (
        <p>
          <mark>Osmosis</mark> is the net movement of water through a
          selectively permeable membrane from the more dilute solution (higher
          water potential) toward the more concentrated solution (lower water
          potential). Here, pressure and temperature are equal and only water
          can cross.
        </p>
      ),
    },
    {
      id: "worked",
      title: "Worked example",
      content: (
        <>
          <p>
            Jar A contains 1% sugar and jar B contains 5%. The membrane passes
            water but blocks sugar. Water molecules cross in both directions,
            but the net movement is <mark>from A to B</mark>, toward the higher
            sugar concentration.
          </p>
          <p>
            The synthetic BridgeCheck answer predicted B to A, toward the more
            dilute side. That reverses the concentration gradient: the
            scientifically supported direction is A to B.
          </p>
        </>
      ),
    },
    {
      id: "terms",
      title: "Related terms",
      content: (
        <ul className="offline-terms">
          <li>
            <strong>Solvent:</strong> water, the substance moving across the
            membrane.
          </li>
          <li>
            <strong>Solute:</strong> sugar, dissolved in the water and blocked
            by this membrane.
          </li>
          <li>
            <strong>Concentration gradient:</strong> the difference between
            the 1% and 5% sugar solutions.
          </li>
          <li>
            <strong>Diffusion:</strong> net movement down a concentration
            gradient; <mark>osmosis</mark> specifically describes water
            crossing a selectively permeable membrane.
          </li>
        </ul>
      ),
    },
  ];

  return (
    <section className="offline-lesson panel" aria-labelledby="offline-story-title">
      <div className="offline-story">
        <p className="offline-kicker">Fixed synthetic story · Story Mode</p>
        <h2 id="offline-story-title">Two jars, one water-permeable membrane</h2>
        <p>
          Mira and Asha compare jar A, with 1% sugar, and jar B, with 5% sugar.
          The membrane lets water pass but keeps sugar in its jar. A synthetic
          learner first predicts that water will move from B to A because A is
          less concentrated.
        </p>
        <p>
          That prediction reverses the net direction. Water is present on both
          sides and crosses both ways, but more water moves toward the side
          with higher solute concentration. The net movement is A to B:{" "}
          <mark>osmosis</mark>.
        </p>
      </div>

      <div className="offline-learning-tools" aria-label="Fixed learning content">
        {sections.map((section) => (
          <section className="offline-learning-tool" key={section.id}>
            <button
              className="offline-tool-button"
              type="button"
              aria-expanded={open[section.id]}
              aria-controls={`offline-content-${section.id}`}
              onClick={() =>
                setOpen((current) => ({
                  ...current,
                  [section.id]: !current[section.id],
                }))
              }
            >
              <span>{section.title}</span>
              <ChevronDown aria-hidden="true" size={18} />
            </button>
            {open[section.id] && (
              <div
                className="offline-tool-content"
                id={`offline-content-${section.id}`}
                role="region"
                aria-label={section.title}
              >
                {section.content}
              </div>
            )}
          </section>
        ))}
      </div>

      <details className="offline-reflection">
        <summary>
          Reflection: what if both jars had the same sugar concentration?
        </summary>
        <p>
          Water molecules would still cross both ways, but equal conditions
          would produce no preferred net direction. The difference in
          concentration—not a one-way movement of water—is what explains the
          A-to-B net flow in this example.
        </p>
      </details>

      <div className="offline-source">
        <h3>Separate source reference</h3>
        <p>
          This source disclosure is independent of the Definition, Worked
          example, and Related terms controls above.
        </p>
        <SourceTrace
          language="en"
          title={source.title}
          page={source.page}
          source={{ id: source.id, quote: source.quote, term: "osmosis" }}
          provenance="bhashabridge_demo"
        />
      </div>
    </section>
  );
}

export default function OfflineDemo() {
  const [data, setData] = useState<OfflineDemoData>();
  const [stage, setStage] = useState<Stage>("bridgecheck");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/offline-demo", {
        cache: "no-store",
        signal: AbortSignal.timeout(10000),
      });
      if (!response.ok) throw new Error("offline_demo_unavailable");
      setData(parseDemo(await response.json()));
    } catch {
      setData(undefined);
      setError(
        "The synthetic demo fixture service is unavailable. No live evaluation was attempted.",
      );
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const stageNames: [Stage, string, string][] = [
    ["bridgecheck", "BridgeCheck", "1"],
    ["intervention", "Intervention", "2"],
    ["bridgeback", "BridgeBack", "3"],
    ["insights", "Learning Insights", "4"],
  ];

  return (
    <section className="offline-demo wrap">
      <aside
        className="offline-demo-banner"
        role="note"
        aria-label={LABEL}
      >
        <div>
          <strong>{LABEL}</strong>
          <p>
            Fixed synthetic examples only. No learner input is collected or
            scored, and nothing is saved.
          </p>
        </div>
        <Link className="offline-live-link" href="/learn">
          Leave demo · open live learning
        </Link>
      </aside>
      <nav className="offline-stage-nav" aria-label="Offline demo stage navigation">
        {stageNames.map(([key, name, number]) => (
          <button
            type="button"
            key={key}
            className="offline-stage-button"
            aria-current={stage === key ? "step" : undefined}
            disabled={!data || busy}
            onClick={() => setStage(key)}
          >
            <span className="offline-stage-number">{number}</span>
            <span>{name}</span>
          </button>
        ))}
      </nav>
      {busy ? (
        <Feedback state="loading">Loading the fixed synthetic fixture…</Feedback>
      ) : error || !data ? (
        <div className="panel space-y-4">
          <Feedback state="error">{error || "Demo data unavailable."}</Feedback>
          <Button onClick={() => void load()}>Retry synthetic fixture</Button>
        </div>
      ) : stage === "bridgecheck" ? (
        <div className="offline-stage-content">
          <header className="offline-stage-heading">
            <p className="offline-kicker">Stage 1 of 4 · Synthetic baseline</p>
            <h1>BridgeCheck</h1>
            <p>Fixed osmosis example and synthetic learner responses.</p>
          </header>
          <AttemptCard
            title="Baseline synthetic example"
            attempt={data.bridgecheck}
            source={data.source}
          />
          <Button onClick={() => setStage("intervention")}>
            Continue to intervention <ArrowRight size={17} />
          </Button>
        </div>
      ) : stage === "intervention" ? (
        <div className="offline-stage-content">
          <header className="offline-stage-heading">
            <p className="offline-kicker">Stage 2 of 4 · Fixed intervention</p>
            <h1>Intervention</h1>
            <p>
              A prewritten Story Mode example corrects the reversed-gradient
              misconception. Its learning controls and source reference are
              separate.
            </p>
          </header>
          <OfflineLesson source={data.source} />
          <Button onClick={() => setStage("bridgeback")}>
            Continue to BridgeBack <ArrowRight size={17} />
          </Button>
        </div>
      ) : stage === "bridgeback" ? (
        <div className="offline-stage-content">
          <header className="offline-stage-heading">
            <p className="offline-kicker">Stage 3 of 4 · New synthetic example</p>
            <h1>BridgeBack</h1>
            <p>A fixed second osmosis example with separate synthetic scores.</p>
          </header>
          <AttemptCard
            title="Synthetic reassessment"
            attempt={data.bridgeback}
            source={data.source}
          />
          <Button onClick={() => setStage("insights")}>
            View Learning Insights <ArrowRight size={17} />
          </Button>
        </div>
      ) : (
        <div className="offline-stage-content">
          <header className="offline-stage-heading">
            <p className="offline-kicker">Stage 4 of 4 · Fixed comparison</p>
            <p>Diagnostic summaries for these synthetic examples only.</p>
          </header>
          <div className="offline-insights-back">
            <Button variant="outline" onClick={() => setStage("bridgeback")}>
              <ArrowLeft size={17} /> Back to BridgeBack
            </Button>
          </div>
          <InsightsView offlineData={insights} offlineDemo />
        </div>
      )}
    </section>
  );
}
