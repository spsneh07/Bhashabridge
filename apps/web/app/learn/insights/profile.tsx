"use client";

import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  CheckCircle2,
  CircleAlert,
  HelpCircle,
  Minus,
} from "lucide-react";
import type { CompleteInsights, Evidence } from "./contracts";
import { insightMessages, profileMessages } from "./messages";
import "./profile.css";

type ProfileItem = {
  id: string;
  text: string;
  tone: "strength" | "practice" | "partial" | "unknown";
};

function outcomeTone(outcome: CompleteInsights["baseline"]["outcome"]) {
  if (outcome === "UNDERSTANDING_DEMONSTRATED") return "understanding";
  if (outcome === "INCONCLUSIVE") return "inconclusive";
  return "gap";
}

function ScoreMeter({
  score,
  notAssessedLabel,
  stageLabel,
}: {
  score: 0 | 1 | 2 | null;
  notAssessedLabel: string;
  stageLabel: string;
}) {
  return (
    <span className="bp-stage-meter">
      <span className="bp-stage-tag" aria-hidden="true">
        {stageLabel}
      </span>
      {score === null ? (
        <span
          className="bp-chip bp-chip-null"
          data-bp-score="null"
          aria-label={`${stageLabel}: ${notAssessedLabel}`}
        >
          <HelpCircle size={13} aria-hidden="true" />
          <span>{notAssessedLabel}</span>
        </span>
      ) : (
        <span
          className={`bp-chip bp-chip-${score}`}
          data-bp-score={String(score)}
          aria-label={`${stageLabel}: ${score} / 2`}
        >
          <span className="bp-segments" aria-hidden="true">
            <i className={score >= 1 ? "is-filled" : ""} />
            <i className={score >= 2 ? "is-filled" : ""} />
          </span>
          <span className="bp-score-text">{score}/2</span>
        </span>
      )}
    </span>
  );
}

function ChangeBadge({
  change,
  label,
}: {
  change: CompleteInsights["comparison"]["concept"];
  label: string;
}) {
  const Icon =
    change === "improved"
      ? ArrowUpRight
      : change === "lower"
        ? ArrowDownRight
        : change === "unchanged"
          ? Minus
          : HelpCircle;
  return (
    <span className={`bp-change bp-change-${change}`}>
      <Icon size={14} aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
}

function pushAxisNotes(
  axisKey: "concept" | "term",
  axisLabel: string,
  score: 0 | 1 | 2 | null,
  evidence: Evidence | null,
  p: ReturnType<typeof profileMessages>,
  strengths: ProfileItem[],
  practice: ProfileItem[],
) {
  const status = evidence?.status ?? null;

  if (score === 2) {
    if (status === "correct") {
      strengths.push({
        id: `${axisKey}-strength`,
        text: axisKey === "concept" ? p.strengthConcept : p.strengthTerm,
        tone: "strength",
      });
    } else if (status === "contradictory") {
      practice.push({
        id: `${axisKey}-contradictory`,
        text: p.practiceContradictory(axisLabel),
        tone: "unknown",
      });
    } else if (status === "definition_only") {
      practice.push({
        id: `${axisKey}-definition`,
        text: p.practiceDefinitionOnly(axisLabel),
        tone: "partial",
      });
    } else if (!evidence || status === "missing") {
      practice.push({
        id: `${axisKey}-missing-evidence`,
        text: p.scoreWithoutEvidence(axisLabel, score),
        tone: "unknown",
      });
    } else {
      practice.push({
        id: `${axisKey}-partial-status`,
        text: p.practicePartial(axisLabel),
        tone: "partial",
      });
    }
    return;
  }

  if (score === 1) {
    if (status === "contradictory") {
      practice.push({
        id: `${axisKey}-contradictory`,
        text: p.practiceContradictory(axisLabel),
        tone: "unknown",
      });
    } else if (status === "definition_only") {
      practice.push({
        id: `${axisKey}-definition`,
        text: p.practiceDefinitionOnly(axisLabel),
        tone: "partial",
      });
    } else {
      practice.push({
        id: `${axisKey}-partial`,
        text: p.practicePartial(axisLabel),
        tone: "partial",
      });
    }
    return;
  }

  if (score === 0) {
    if (status === "contradictory") {
      practice.push({
        id: `${axisKey}-contradictory`,
        text: p.practiceContradictory(axisLabel),
        tone: "unknown",
      });
    } else {
      practice.push({
        id: `${axisKey}-zero`,
        text: p.practiceScoreZero(axisLabel),
        tone: "practice",
      });
    }
    return;
  }

  // score === null (Not assessed — never conflated with 0)
  if (status === "contradictory") {
    practice.push({
      id: `${axisKey}-contradictory`,
      text: p.practiceContradictory(axisLabel),
      tone: "unknown",
    });
  } else if (status === "missing") {
    practice.push({
      id: `${axisKey}-missing`,
      text: p.practiceMissing(axisLabel),
      tone: "unknown",
    });
  } else if (status === "definition_only") {
    practice.push({
      id: `${axisKey}-definition`,
      text: p.practiceDefinitionOnly(axisLabel),
      tone: "partial",
    });
  } else {
    practice.push({
      id: `${axisKey}-null`,
      text: p.practiceNotAssessed(axisLabel),
      tone: "unknown",
    });
  }
}

export function deriveProfileNotes(data: CompleteInsights) {
  const p = profileMessages(data.language);
  const messages = insightMessages(data);
  const strengths: ProfileItem[] = [];
  const practice: ProfileItem[] = [];

  pushAxisNotes(
    "concept",
    messages.conceptAxis,
    data.reassessment.concept,
    data.reassessment.applicationEvidence,
    p,
    strengths,
    practice,
  );
  pushAxisNotes(
    "term",
    messages.termAxis,
    data.reassessment.terminology,
    data.reassessment.terminologyEvidence,
    p,
    strengths,
    practice,
  );

  if (
    data.comparison.misconception === "no_longer_evidenced" &&
    data.reassessment.concept === 2 &&
    data.reassessment.applicationEvidence?.status === "correct"
  ) {
    strengths.push({
      id: "misconception-absent",
      text: p.strengthErrorAbsent,
      tone: "strength",
    });
  } else if (data.comparison.misconception === "still_evidenced") {
    practice.push({
      id: "misconception-still",
      text: p.practiceSameError,
      tone: "practice",
    });
  } else if (data.comparison.misconception === "different") {
    practice.push({
      id: "misconception-different",
      text: p.practiceDifferentError,
      tone: "practice",
    });
  }

  return { strengths, practice };
}

export default function BridgeProfile({
  data,
  offlineDemo = false,
}: {
  data: CompleteInsights;
  offlineDemo?: boolean;
}) {
  const p = profileMessages(data.language);
  const messages = insightMessages(data);
  const { strengths, practice } = deriveProfileNotes(data);

  const axes = [
    {
      id: "concept",
      label: messages.conceptAxis,
      before: data.baseline.concept,
      after: data.reassessment.concept,
      change: data.comparison.concept,
    },
    {
      id: "terminology",
      label: messages.termAxis,
      before: data.baseline.terminology,
      after: data.reassessment.terminology,
      change: data.comparison.terminology,
    },
  ] as const;

  const caveats: string[] = [];
  if (data.reassessment.outcome === "INCONCLUSIVE") {
    caveats.push(p.inconclusiveCaveat);
  }
  if (data.reassessment.clarificationSkipped) {
    caveats.push(p.skippedCaveat);
  }

  return (
    <section
      className={`insight-panel panel bridge-profile${offlineDemo ? " is-synthetic" : ""}`}
      aria-labelledby="bridge-profile-heading"
      data-offline-demo={offlineDemo ? "true" : "false"}
    >
      <div className="bp-header">
        <div>
          <h2 id="bridge-profile-heading">
            {offlineDemo ? p.syntheticHeading : p.heading}
          </h2>
          <p className="bp-subtitle">
            {offlineDemo ? p.syntheticSubtitle : p.subtitle}
          </p>
        </div>
        <span
          className={`bp-scope-chip${offlineDemo ? " is-synthetic" : ""}`}
          role={offlineDemo ? "note" : undefined}
        >
          {offlineDemo ? p.syntheticChip : p.scopeChip}
        </span>
      </div>

      <div className="bp-transition" aria-label={p.transitionLabel}>
        <span className="bp-transition-kicker">{p.transitionLabel}</span>
        <div className="bp-transition-row">
          <span
            className={`bp-outcome-pill bp-outcome-${outcomeTone(data.baseline.outcome)}`}
            data-bp-outcome-baseline={data.baseline.outcome}
          >
            {p.outcomeLabels[data.baseline.outcome]}
          </span>
          <ArrowRight className="bp-arrow" size={16} aria-hidden="true" />
          <span
            className={`bp-outcome-pill bp-outcome-${outcomeTone(data.reassessment.outcome)}`}
            data-bp-outcome-reassessment={data.reassessment.outcome}
          >
            {p.outcomeLabels[data.reassessment.outcome]}
          </span>
        </div>
      </div>

      <div className="bp-dimensions" aria-label={p.dimensionsLabel}>
        {axes.map((axis) => (
          <div className="bp-dimension-row" key={axis.id} data-bp-axis={axis.id}>
            <span className="bp-dimension-label">{axis.label}</span>
            <div className="bp-dimension-meters">
              <ScoreMeter
                score={axis.before}
                notAssessedLabel={p.notAssessed}
                stageLabel={p.baselineShort}
              />
              <ArrowRight className="bp-arrow" size={14} aria-hidden="true" />
              <ScoreMeter
                score={axis.after}
                notAssessedLabel={p.notAssessed}
                stageLabel={p.reassessmentShort}
              />
              <ChangeBadge
                change={axis.change}
                label={p.changeShort[axis.change]}
              />
            </div>
          </div>
        ))}
      </div>

      <div className="bp-notes-grid">
        <div className="bp-note-box is-strength" data-bp-bucket="strengths">
          <h3>
            <CheckCircle2 size={16} aria-hidden="true" />
            <span>
              {offlineDemo ? p.syntheticStrengthsHeading : p.strengthsHeading}
            </span>
          </h3>
          {strengths.length ? (
            <ul>
              {strengths.map((item) => (
                <li key={item.id}>{item.text}</li>
              ))}
            </ul>
          ) : (
            <p className="bp-empty">{p.emptyStrengths}</p>
          )}
        </div>

        <div className="bp-note-box is-practice" data-bp-bucket="practice">
          <h3>
            <CircleAlert size={16} aria-hidden="true" />
            <span>
              {offlineDemo ? p.syntheticPracticeHeading : p.practiceHeading}
            </span>
          </h3>
          {practice.length ? (
            <ul className="bp-practice-list">
              {practice.map((item) => (
                <li
                  key={item.id}
                  className={`bp-item-${item.tone}`}
                  data-bp-item-tone={item.tone}
                >
                  <span className="bp-tone-tag">
                    {item.tone === "practice"
                      ? p.toneLabel.practice
                      : item.tone === "partial"
                        ? p.toneLabel.partial
                        : p.toneLabel.unknown}
                  </span>
                  <span>{item.text}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="bp-empty">{p.emptyPractice}</p>
          )}
        </div>
      </div>

      {caveats.length > 0 && (
        <div className="bp-caveats" role="note">
          {caveats.map((text) => (
            <p key={text}>{text}</p>
          ))}
        </div>
      )}
    </section>
  );
}
