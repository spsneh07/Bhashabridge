"use client";

import Link from "next/link";
import { ArrowRight, BookOpenCheck, ShieldAlert } from "lucide-react";
import { Button } from "../../ui";
import type { CompleteInsights } from "./contracts";
import { insightMessages, offlineNextStepMessage, pathMessages } from "./messages";
import { BridgeReportButton } from "./report";
import "./path.css";

function openEvidenceDisclosure() {
  const details = document.getElementById("insight-evidence");
  if (!(details instanceof HTMLDetailsElement)) return;
  details.open = true;
  const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  details.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth", block: "start" });
  const summary = details.querySelector("summary");
  if (summary instanceof HTMLElement) {
    summary.focus({ preventScroll: true });
  }
}

export function buildBridgePathSteps(data: CompleteInsights) {
  const p = pathMessages(data.language);
  const messages = insightMessages(data);
  const baseSteps = p.outcomes[data.reassessment.outcome].map((step, index) => ({
    id: `${data.reassessment.outcome}-${index + 1}`,
    priority: p.priorities[index],
    title: step.title,
    body: step.body,
    notes: [] as { id: string; text: string; tone: "caution" | "neutral" | "strength" }[],
  }));

  const axes = [
    {
      id: "concept",
      label: messages.conceptAxis,
      score: data.reassessment.concept,
      evidence: data.reassessment.applicationEvidence,
    },
    {
      id: "term",
      label: messages.termAxis,
      score: data.reassessment.terminology,
      evidence: data.reassessment.terminologyEvidence,
    },
  ] as const;

  for (const axis of axes) {
    if (axis.evidence?.status === "contradictory") {
      baseSteps[0].notes.push({
        id: `${axis.id}-conflict`,
        text: p.modConflicting(axis.label),
        tone: "caution",
      });
    } else if (axis.score === null) {
      baseSteps[0].notes.push({
        id: `${axis.id}-null`,
        text: p.modNull(axis.label),
        tone: "neutral",
      });
    } else if (axis.score === 1) {
      baseSteps[1].notes.push({
        id: `${axis.id}-partial`,
        text: p.modPartial(axis.label),
        tone: "neutral",
      });
    } else if (axis.score === 2 && axis.evidence?.status === "correct") {
      baseSteps[1].notes.push({
        id: `${axis.id}-strength`,
        text: p.modVerifiedStrength(axis.label),
        tone: "strength",
      });
    }
  }

  if (data.comparison.misconception === "still_evidenced") {
    baseSteps[0].notes.push({
      id: "misconception-still",
      text: p.modMisconceptionStill,
      tone: "caution",
    });
  } else if (data.comparison.misconception === "different") {
    baseSteps[0].notes.push({
      id: "misconception-diff",
      text: p.modMisconceptionDiff,
      tone: "caution",
    });
  }

  if (data.reassessment.clarificationSkipped) {
    baseSteps[2].notes.push({
      id: "clarification-skipped",
      text: p.modSkipped,
      tone: "neutral",
    });
  }

  return baseSteps;
}

export default function BridgePath({
  data,
  offlineDemo = false,
}: {
  data: CompleteInsights;
  offlineDemo?: boolean;
}) {
  const p = pathMessages(data.language);
  const messages = insightMessages(data);
  const steps = buildBridgePathSteps(data);

  return (
    <section
      className={`insight-panel panel insight-next bridge-path${offlineDemo ? " is-synthetic" : ""}`}
      aria-labelledby="next-step-heading"
      data-bp-path-outcome={data.reassessment.outcome}
      data-bp-next-step={data.nextStep}
      data-offline-demo={offlineDemo ? "true" : "false"}
    >
      <div className="bpath-header">
        <div>
          <h2 id="next-step-heading">
            {offlineDemo ? p.syntheticHeading : p.heading}
          </h2>
          <p className="bpath-lead">
            {offlineDemo ? offlineNextStepMessage(data.topic, data.language) : messages.suggestion}
          </p>
        </div>
        <span
          className={`bpath-chip${offlineDemo ? " is-synthetic" : ""}`}
          role={offlineDemo ? "note" : undefined}
        >
          {offlineDemo ? p.syntheticChip : p.choiceChip}
        </span>
      </div>

      <ol className="bpath-steps">
        {steps.map((step) => (
          <li className="bpath-step" key={step.id}>
            <span className="bpath-priority">{step.priority}</span>
            <h3>{step.title}</h3>
            <p>{step.body}</p>
            {step.notes.length > 0 && (
              <ul className="bpath-notes">
                {step.notes.map((note) => (
                  <li key={note.id} className={`bpath-note bpath-note-${note.tone}`}>
                    {note.text}
                  </li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ol>

      <p className="insight-muted bpath-advisory">{p.advisoryNote}</p>

      <p className="insight-muted">
        {offlineDemo ? p.syntheticOptionalNote : p.optionalNote}
      </p>

      {!offlineDemo ? (
        <>
          <p className="bpath-warning" role="note">
            <ShieldAlert size={16} aria-hidden="true" />
            <span>{p.replaceWarning}</span>
          </p>
          <div className="insight-actions bpath-actions">
            <Button asChild>
              <Link href="/learn">
                {data.language === "hi"
                  ? "नई स्वतंत्र जाँच शुरू करें"
                  : data.language === "hinglish"
                    ? "Naya independent check shuru karein"
                    : "Start a new independent check"}
                <ArrowRight size={17} aria-hidden="true" />
              </Link>
            </Button>
            <Button
              variant="outline"
              type="button"
              onClick={openEvidenceDisclosure}
            >
              <BookOpenCheck size={17} aria-hidden="true" />
              {p.reviewEvidence}
            </Button>
            <BridgeReportButton data={data} offlineDemo={false} />
            <Link className="underline" href="/learn/resume">
              {data.language === "hi"
                ? "इस सत्र पर लौटें"
                : data.language === "hinglish"
                  ? "Is session par lautein"
                  : "Return to this session"}
            </Link>
          </div>
        </>
      ) : (
        <div className="insight-actions bpath-actions">
          <Button
            variant="outline"
            type="button"
            onClick={openEvidenceDisclosure}
          >
            <BookOpenCheck size={17} aria-hidden="true" />
            {p.reviewEvidence}
          </Button>
          <BridgeReportButton data={data} offlineDemo />
        </div>
      )}
    </section>
  );
}
