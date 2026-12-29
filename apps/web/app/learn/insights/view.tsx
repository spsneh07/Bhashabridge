"use client";

import { topicLabel } from "../topic-label";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowRight, BookOpen, CheckCircle2, ChevronDown } from "lucide-react";
import { Button, Feedback, PanelSkeleton } from "../../ui";
import { feedback } from "../check/feedback";
import { protectHistory } from "../check/request";
import { SourceTrace } from "../check/results";
import type { Language } from "../api";
import type {
  Attempt,
  CompleteInsights,
  Evidence,
  Insights,
} from "./contracts";
import {
  insightEvidenceMessages,
  insightMessages,
  offlineNextStepMessage,
  reportMessages,
} from "./messages";
import BridgePath from "./path";
import BridgeProfile from "./profile";
import { BridgeReportButton } from "./report";
import "./insights.css";

type FailureKind =
  | "missing_session"
  | "expired_session"
  | "unavailable"
  | "network"
  | "unexpected";
type Screen =
  | { kind: "loading" }
  | { kind: "error"; failure: FailureKind; language: Language }
  | { kind: "ready"; data: Insights };

class InsightsLoadError extends Error {
  constructor(
    readonly failure: FailureKind,
    readonly language?: Language,
  ) {
    super(failure);
  }
}

const outcomes = [
  "UNDERSTANDING_DEMONSTRATED",
  "LIKELY_LANGUAGE_GAP",
  "POSSIBLE_CONCEPT_GAP",
  "POSSIBLE_MIXED_GAP",
  "INCONCLUSIVE",
] as const;
const evidenceStatuses = [
  "correct",
  "partial",
  "incorrect",
  "ambiguous",
  "contradictory",
  "missing",
  "definition_only",
] as const;
const choices = [
  "term_only",
  "concept",
  "both",
  "extension",
  "learner_choice",
] as const;
const formats = ["story", "visual", "steps"] as const;
const changes = ["improved", "unchanged", "lower", "insufficient"] as const;
const patterns = [
  "both_improved",
  "concept_improved",
  "terminology_improved",
  "mixed",
  "lower",
  "stable_strength",
  "persistent_gap",
  "inconclusive",
] as const;
const misconceptionChanges = [
  "still_evidenced",
  "no_longer_evidenced",
  "different",
  "insufficient",
] as const;
const nextSteps = [
  "independent_application",
  "term_practice",
  "concept_practice",
  "combined_practice",
  "more_evidence",
] as const;
const activities = ["concept", "term_only", "extension"] as const;
const languages = ["en", "hi", "hinglish"] as const;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isStringOrNull(value: unknown): value is string | null {
  return value === null || typeof value === "string";
}

function isLanguage(value: unknown): value is Language {
  return typeof value === "string" && languages.includes(value as Language);
}

function isScore(value: unknown): value is 0 | 1 | 2 | null {
  return value === 0 || value === 1 || value === 2 || value === null;
}

function isEvidence(value: unknown): value is Evidence | null {
  if (value === null) return true;
  return (
    isRecord(value) &&
    typeof value.status === "string" &&
    evidenceStatuses.includes(value.status as (typeof evidenceStatuses)[number]) &&
    isStringOrNull(value.response) &&
    isStringOrNull(value.clarification) &&
    isStringOrNull(value.excerpt) &&
    isStringOrNull(value.reasoning) &&
    isStringOrNull(value.source)
  );
}

function isAttempt(value: unknown): value is Attempt {
  return (
    isRecord(value) &&
    isScore(value.concept) &&
    isScore(value.terminology) &&
    typeof value.outcome === "string" &&
    outcomes.includes(value.outcome as (typeof outcomes)[number]) &&
    isEvidence(value.applicationEvidence) &&
    isEvidence(value.terminologyEvidence) &&
    isStringOrNull(value.misconception) &&
    typeof value.clarificationSkipped === "boolean"
  );
}

function isCompleteInsights(value: unknown): value is CompleteInsights {
  if (!isRecord(value) || value.state !== "complete" || !isLanguage(value.language))
    return false;
  if (
    typeof value.topic !== "string" ||
    typeof value.sourceId !== "string" ||
    !isStringOrNull(value.sourceTitle) ||
    (value.sourcePage !== null &&
      (!Number.isInteger(value.sourcePage) || (value.sourcePage as number) < 1)) ||
    !isAttempt(value.baseline) ||
    !isAttempt(value.reassessment) ||
    !isRecord(value.comparison) ||
    !isRecord(value.journey)
  )
    return false;

  const comparison = value.comparison;
  const journey = value.journey;
  return (
    typeof comparison.concept === "string" &&
    changes.includes(comparison.concept as (typeof changes)[number]) &&
    typeof comparison.terminology === "string" &&
    changes.includes(comparison.terminology as (typeof changes)[number]) &&
    typeof comparison.pattern === "string" &&
    patterns.includes(comparison.pattern as (typeof patterns)[number]) &&
    typeof comparison.misconception === "string" &&
    misconceptionChanges.includes(
      comparison.misconception as (typeof misconceptionChanges)[number],
    ) &&
    typeof journey.recommended === "string" &&
    choices.includes(journey.recommended as (typeof choices)[number]) &&
    (journey.selected === null ||
      (typeof journey.selected === "string" &&
        choices.includes(journey.selected as (typeof choices)[number]))) &&
    (journey.override === null || typeof journey.override === "boolean") &&
    (journey.format === null ||
      (typeof journey.format === "string" &&
        formats.includes(journey.format as (typeof formats)[number]))) &&
    Array.isArray(journey.completed) &&
    journey.completed.every(
      (item) =>
        typeof item === "string" &&
        activities.includes(item as (typeof activities)[number]),
    ) &&
    typeof journey.combinedCompleted === "boolean" &&
    journey.bridgeBackCompleted === true &&
    typeof value.nextStep === "string" &&
    nextSteps.includes(value.nextStep as (typeof nextSteps)[number])
  );
}

export function parseInsights(value: unknown): Insights {
  if (!isRecord(value) || !isLanguage(value.language))
    throw new InsightsLoadError("unexpected");
  if (value.state === "complete") {
    if (!isCompleteInsights(value)) throw new InsightsLoadError("unexpected");
    const copyEvidence = (evidence: Evidence | null): Evidence | null =>
      evidence && {
        status: evidence.status,
        response: evidence.response,
        clarification: evidence.clarification,
        excerpt: evidence.excerpt,
        reasoning: evidence.reasoning,
        source: evidence.source,
      };
    const copyAttempt = (attempt: Attempt): Attempt => ({
      concept: attempt.concept,
      terminology: attempt.terminology,
      outcome: attempt.outcome,
      applicationEvidence: copyEvidence(attempt.applicationEvidence),
      terminologyEvidence: copyEvidence(attempt.terminologyEvidence),
      misconception: attempt.misconception,
      clarificationSkipped: attempt.clarificationSkipped,
    });
    return {
      state: "complete",
      language: value.language,
      topic: value.topic,
      sourceId: value.sourceId,
      sourceTitle: value.sourceTitle,
      sourcePage: value.sourcePage,
      baseline: copyAttempt(value.baseline),
      reassessment: copyAttempt(value.reassessment),
      comparison: {
        concept: value.comparison.concept,
        terminology: value.comparison.terminology,
        pattern: value.comparison.pattern,
        misconception: value.comparison.misconception,
      },
      journey: {
        recommended: value.journey.recommended,
        selected: value.journey.selected,
        override: value.journey.override,
        format: value.journey.format,
        completed: [...value.journey.completed],
        combinedCompleted: value.journey.combinedCompleted,
        bridgeBackCompleted: true,
      },
      nextStep: value.nextStep,
    };
  }
  if (
    value.state === "baseline" ||
    value.state === "support" ||
    value.state === "bridgeback" ||
    value.state === "unavailable"
  ) {
    return { state: value.state, language: value.language };
  }
  throw new InsightsLoadError("unexpected");
}

async function readInsights(signal: AbortSignal): Promise<Insights> {
  const response = await fetch("/api/insights", {
    credentials: "same-origin",
    cache: "no-store",
    signal,
  });
  if (!response.ok) {
    let payload: unknown;
    try {
      payload = await response.json();
    } catch {
      payload = undefined;
    }
    const language =
      isRecord(payload) && isLanguage(payload.language)
        ? payload.language
        : undefined;
    const code = isRecord(payload) ? payload.code : undefined;
    if (response.status === 404) {
      throw new InsightsLoadError(
        code === "missing_session" ? "missing_session" : "expired_session",
        language,
      );
    }
    if (response.status >= 500) {
      throw new InsightsLoadError("unavailable", language);
    }
    throw new InsightsLoadError("unexpected", language);
  }
  try {
    return parseInsights(await response.json());
  } catch (error) {
    if (error instanceof InsightsLoadError) throw error;
    throw new InsightsLoadError("unexpected");
  }
}

function statusMessage(language: Language, state: Insights["state"]) {
  const { t } = feedback(language);
  switch (state) {
    case "baseline":
      return t(
        "Your BridgeCheck is not complete yet. Resume it to see a comparison after an independent BridgeBack check.",
        "आपका BridgeCheck अभी पूरा नहीं हुआ है। स्वतंत्र BridgeBack जाँच के बाद तुलना देखने के लिए इसे फिर शुरू करें।",
        "Aapka BridgeCheck abhi complete nahi hua. Independent BridgeBack check ke baad comparison dekhne ke liye ise resume karein.",
      );
    case "support":
      return t(
        "Your baseline is saved. Complete your chosen support and independent BridgeBack check to see Learning Insights.",
        "आपका प्रारंभिक आकलन सहेजा गया है। Learning Insights देखने के लिए चुनी हुई सहायता और स्वतंत्र BridgeBack जाँच पूरी करें।",
        "Aapka baseline save hai. Learning Insights dekhne ke liye chuni hui support aur independent BridgeBack check complete karein.",
      );
    case "bridgeback":
      return t(
        "Your independent BridgeBack check is still in progress. Resume it when you are ready; this view does not show earlier answers or scores.",
        "आपकी स्वतंत्र BridgeBack जाँच अभी जारी है। तैयार होने पर इसे फिर शुरू करें; यहाँ पहले के उत्तर या अंक नहीं दिखाए जाते।",
        "Aapka independent BridgeBack check abhi chal raha hai. Taiyaar hon to resume karein; yahan pehle ke answers ya scores nahi dikhte.",
      );
    case "unavailable":
      return t(
        "This session does not contain a comparable pair of independent checks. Return to your session to review its current stage.",
        "इस सत्र में तुलना के लिए स्वतंत्र जाँचों की जोड़ी उपलब्ध नहीं है। मौजूदा चरण देखने के लिए अपने सत्र पर लौटें।",
        "Is session mein compare karne ke liye independent checks ki pair available nahi hai. Current stage dekhne ke liye session par lautein.",
      );
    case "complete":
      return "";
  }
}

function errorMessage(language: Language, kind: FailureKind) {
  const { t } = feedback(language);
  switch (kind) {
    case "missing_session":
      return t(
        "There is no active learning session to show. Start a new check to continue.",
        "दिखाने के लिए कोई सक्रिय शिक्षण सत्र नहीं है। आगे बढ़ने के लिए नई जाँच शुरू करें।",
        "Dikhane ke liye koi active learning session nahi hai. Aage badhne ke liye naya check shuru karein.",
      );
    case "expired_session":
      return t(
        "This learning session is no longer available. Start a new check to continue.",
        "यह शिक्षण सत्र अब उपलब्ध नहीं है। आगे बढ़ने के लिए नई जाँच शुरू करें।",
        "Yeh learning session ab available nahi hai. Aage badhne ke liye naya check shuru karein.",
      );
    case "unavailable":
      return t(
        "Learning Insights could not be loaded right now. Your saved learning work is unchanged. You can try again.",
        "अभी Learning Insights लोड नहीं हो सकीं। आपका सहेजा हुआ काम सुरक्षित है। आप फिर कोशिश कर सकते हैं।",
        "Abhi Learning Insights load nahi hui. Aapka saved learning work waise hi hai. Aap dobara try kar sakte hain.",
      );
    case "network":
      return t(
        "A connection problem prevented Learning Insights from loading. Your saved learning work is unchanged. You can retry.",
        "कनेक्शन की समस्या से Learning Insights लोड नहीं हुईं। आपका सहेजा हुआ काम सुरक्षित है। आप फिर कोशिश कर सकते हैं।",
        "Connection problem ki wajah se Learning Insights load nahi hui. Aapka saved learning work waise hi hai. Dobara try karein.",
      );
    case "unexpected":
      return t(
        "Learning Insights returned an unexpected response. No new assessment was started. You can try loading it again.",
        "Learning Insights से अनपेक्षित उत्तर मिला। कोई नया आकलन शुरू नहीं हुआ। आप इसे फिर लोड कर सकते हैं।",
        "Learning Insights se unexpected response mila. Naya assessment shuru nahi hua. Aap ise dobara load kar sakte hain.",
      );
  }
}

function uniqueTextFields(evidence: Evidence) {
  const candidates = [
    ["response", evidence.response],
    ["clarification", evidence.clarification],
    ["excerpt", evidence.excerpt],
    ["reasoning", evidence.reasoning],
  ] as const;
  const seen = new Set<string>();
  return candidates.filter(([, text]) => {
    if (!text || seen.has(text)) return false;
    seen.add(text);
    return true;
  });
}

function AttemptEvidence({
  attempt,
  label,
  language,
  offlineDemo,
}: {
  attempt: Attempt;
  label: string;
  language: Language;
  offlineDemo: boolean;
}) {
  const { t } = feedback(language);
  const messages = insightEvidenceMessages(language);
  const axes = [
    [messages.conceptAxis, attempt.applicationEvidence],
    [messages.termAxis, attempt.terminologyEvidence],
  ] as const;

  return (
    <section className="insight-attempt">
      <h3>{label}</h3>
      <div className="insight-evidence-grid">
        {axes.map(([axis, evidence]) => (
          <article className="insight-evidence-card" key={axis}>
            <h4>{axis}</h4>
            {evidence ? (
              <>
                <p className="insight-evidence-status">
                  {messages.evidenceStatus[evidence.status]}
                </p>
                {uniqueTextFields(evidence).length ? (
                  uniqueTextFields(evidence).map(([field, text]) => (
                    <div className="insight-quote" key={field}>
                      <strong>
                        {offlineDemo
                          ? field === "clarification"
                            ? "Synthetic follow-up response"
                            : field === "excerpt"
                              ? "Verified synthetic span"
                              : field === "reasoning"
                                ? "Recorded synthetic reasoning"
                                : "Synthetic learner response"
                          : field === "response"
                          ? t("Learner response", "शिक्षार्थी का उत्तर", "Learner response")
                          : field === "clarification"
                            ? t("Follow-up response", "अनुवर्ती उत्तर", "Follow-up response")
                            : field === "excerpt"
                              ? t("Verified learner span", "सत्यापित उत्तर अंश", "Verified response ka hissa")
                              : t("Recorded reasoning", "दर्ज किया गया तर्क", "Record ki gayi reasoning")}
                      </strong>
                      {/* Response language is not recorded separately from the UI language. */}
                      <blockquote dir="auto" lang="und">
                        {text}
                      </blockquote>
                    </div>
                  ))
                ) : (
                  <p className="insight-muted">
                    {t(
                      offlineDemo
                        ? "No verified synthetic quotation is available for this item."
                        : "No verified learner quotation is available for this item.",
                      "इस मद के लिए सत्यापित शिक्षार्थी उद्धरण उपलब्ध नहीं है।",
                      "Is item ke liye verified learner quote available nahi hai.",
                    )}
                  </p>
                )}
              </>
            ) : (
              <p className="insight-muted">
                {t(
                  "No verified evidence record is available for this dimension.",
                  "इस आयाम के लिए सत्यापित प्रमाण उपलब्ध नहीं है।",
                  "Is dimension ke liye verified evidence record available nahi hai.",
                )}
              </p>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

function CompleteView({
  data,
  offlineDemo,
}: {
  data: CompleteInsights;
  offlineDemo: boolean;
}) {
  const { t } = feedback(data.language);
  const skipped = t(
    "A clarification was skipped for this check.",
    "इस जाँच में स्पष्टीकरण का उत्तर नहीं दिया गया।",
    "Is check mein clarification skip ki gayi.",
  );
  const messages = insightMessages(data);
  const [evidenceOpen, setEvidenceOpen] = useState(false);
  const sourceQuotes = Array.from(
    new Set(
      [
        data.baseline.applicationEvidence?.source,
        data.baseline.terminologyEvidence?.source,
        data.reassessment.applicationEvidence?.source,
        data.reassessment.terminologyEvidence?.source,
      ].filter((quote): quote is string => Boolean(quote)),
    ),
  );
  const axes = [
    {
      id: "concept",
      label: messages.conceptAxis,
      baseline: data.baseline.concept,
      reassessment: data.reassessment.concept,
      change: messages.concept,
    },
    {
      id: "terminology",
      label: messages.termAxis,
      baseline: data.baseline.terminology,
      reassessment: data.reassessment.terminology,
      change: messages.terminology,
    },
  ] as const;
  const outcomeLabels = reportMessages(data.language).outcomeLabels;
  const baselineOutcome = offlineDemo
    ? `Synthetic diagnostic outcome: ${outcomeLabels[data.baseline.outcome]}`
    : messages.baseline;
  const reassessmentOutcome = offlineDemo
    ? `Synthetic diagnostic outcome: ${outcomeLabels[data.reassessment.outcome]}`
    : messages.reassessment;

  const nextLead = offlineDemo
    ? offlineNextStepMessage(data.topic, data.language)
    : messages.suggestion;
  const compactScore = (s: 0 | 1 | 2 | null) =>
    s === null ? t("N/A", "लागू नहीं", "N/A") : `${s}/2`;
  const supportSummary = [
    messages.selected ?? messages.recommended,
    messages.format
      ? offlineDemo
        ? t(
            `${messages.format} is part of the fixed demo fixture`,
            `${messages.format} इस स्थिर डेमो उदाहरण का हिस्सा है`,
            `${messages.format} is fixed demo fixture ka hissa hai`,
          )
        : messages.format
      : null,
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <>
      <section className="insight-panel panel insight-summary-card" aria-labelledby="insight-summary">
        <div className="insight-summary-top">
          <div className="insight-topic">
            <BookOpen size={18} aria-hidden="true" />
            <span>{topicLabel(data.topic, data.language)}</span>
          </div>
          <span className="insight-pattern-chip">{messages.summary}</span>
        </div>
        <h2 id="insight-summary">
          {offlineDemo
            ? "Synthetic learning comparison"
            : t("Your learning journey", "आपकी सीखने की यात्रा", "Aapki learning journey")}
        </h2>
        <div className="insight-outcomes insight-outcomes-compact">
          <article>
            <h3>{messages.baselineLabel}</h3>
            <p>{baselineOutcome}</p>
            {data.baseline.clarificationSkipped && <p className="insight-note">{skipped}</p>}
          </article>
          <article>
            <h3>{messages.reassessmentLabel}</h3>
            <p>{reassessmentOutcome}</p>
            {data.reassessment.clarificationSkipped && <p className="insight-note">{skipped}</p>}
          </article>
        </div>

        <div className="insight-compact-scores" aria-label={t("Independent scores", "स्वतंत्र अंक", "Independent scores")}>
          {axes.map((axis) => (
            <div className="insight-compact-row" key={axis.id}>
              <strong>{axis.label}</strong>
              <span className="insight-compact-delta">
                <span className={"insight-score insight-score-bar " + (axis.baseline === null ? "is-unknown" : `score-${axis.baseline}`)}>
                  {axis.baseline !== null && (
                    <span className="insight-segs" aria-hidden="true">
                      <i className={axis.baseline >= 1 ? "is-on" : ""} />
                      <i className={axis.baseline >= 2 ? "is-on" : ""} />
                    </span>
                  )}
                  <span>{compactScore(axis.baseline)}</span>
                </span>
                <span aria-hidden="true">→</span>
                <span className={"insight-score insight-score-bar " + (axis.reassessment === null ? "is-unknown" : `score-${axis.reassessment}`)}>
                  {axis.reassessment !== null && (
                    <span className="insight-segs" aria-hidden="true">
                      <i className={axis.reassessment >= 1 ? "is-on" : ""} />
                      <i className={axis.reassessment >= 2 ? "is-on" : ""} />
                    </span>
                  )}
                  <span>{compactScore(axis.reassessment)}</span>
                </span>
              </span>
              <span className="insight-compact-change">{axis.change}</span>
            </div>
          ))}
        </div>

        <div className="insight-next-strip">
          <span className="insight-next-kicker">
            {offlineDemo
              ? t("Next synthetic example", "अगला सिंथेटिक उदाहरण", "Agla synthetic example")
              : t("Recommended next step", "सुझाया गया अगला कदम", "Recommended next step")}
          </span>
          <p className="bpath-lead">{nextLead}</p>
        </div>

        {supportSummary && (
          <p className="insight-muted insight-support-line">{supportSummary}</p>
        )}

        <div className="insight-actions insight-summary-actions">
          <BridgeReportButton data={data} offlineDemo={offlineDemo} />
          <Button
            variant="outline"
            type="button"
            onClick={() => {
              const el = document.getElementById("insight-evidence");
              if (el instanceof HTMLDetailsElement) {
                el.open = true;
                const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
                el.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
                el.querySelector("summary")?.focus({ preventScroll: true });
              }
            }}
          >
            {offlineDemo
              ? "Review evidence"
              : t("Review evidence", "प्रमाण देखें", "Evidence dekhein")}
          </Button>
        </div>

        <p className="insight-limitation">
          {offlineDemo
            ? "These fixed responses are two synthetic examples; their difference does not establish a general learning change."
            : messages.limitation}
        </p>
      </section>

      <details className="insight-panel panel insight-details">
        <summary>
          <span>
            {t("Detailed diagnostic profile", "विस्तृत निदान प्रोफ़ाइल", "Detailed diagnostic profile")}
          </span>
          <ChevronDown className="insight-chevron" size={18} aria-hidden="true" />
        </summary>
        <BridgeProfile data={data} offlineDemo={offlineDemo} />
      </details>

      <details className="insight-panel panel insight-details">
        <summary>
          <span>
            {offlineDemo
              ? "Reasoning details & fixed intervention"
              : t("Reasoning details & support history", "तर्क विवरण और सहायता इतिहास", "Reasoning details aur support history")}
          </span>
          <ChevronDown className="insight-chevron" size={18} aria-hidden="true" />
        </summary>
        <section className="insight-subsection" aria-labelledby="misconception-heading">
          <h2 id="misconception-heading">
            {t("Reasoning to notice", "ध्यान देने योग्य तर्क", "Reasoning to notice")}
          </h2>
          <p>{messages.misconception}</p>
          <div className="insight-misconceptions">
            <article>
              <h3>{messages.baselineLabel}</h3>
              <p>{messages.misconceptionDetail(data.baseline.misconception)}</p>
            </article>
            <article>
              <h3>{messages.reassessmentLabel}</h3>
              <p>{messages.misconceptionDetail(data.reassessment.misconception)}</p>
            </article>
          </div>
          <p className="insight-muted">
            {t(
              "This describes only the recorded examples; it is not a permanent label.",
              "यह केवल दर्ज उदाहरणों का वर्णन है; यह स्थायी पहचान नहीं है।",
              "Yeh sirf record kiye examples ka varnan hai; permanent label nahi.",
            )}
          </p>
        </section>

        <section className="insight-subsection" aria-labelledby="journey-heading">
          <h2 id="journey-heading">
            {offlineDemo
              ? "Fixed intervention in this demo"
              : t("Support and activity history", "सहायता और गतिविधि का विवरण", "Support aur activity history")}
          </h2>
          <dl className="insight-journey">
            <div>
              <dt>
                {offlineDemo
                  ? "Suggested support"
                  : t("Recommended support", "सुझाई गई सहायता", "Recommended support")}
              </dt>
              <dd>{messages.recommended}</dd>
            </div>
            <div>
              <dt>
                {offlineDemo
                  ? "Support shown in the fixture"
                  : t("Selected support", "चुनी गई सहायता", "Selected support")}
              </dt>
              <dd>
                {messages.selected ??
                  t("No selection recorded", "कोई विकल्प दर्ज नहीं", "Koi selection record nahi hui")}
              </dd>
            </div>
            <div>
              <dt>
                {offlineDemo
                  ? "Fixed demo format"
                  : t("Saved format", "सहेजा गया तरीका", "Saved format")}
              </dt>
              <dd>
                {messages.format ??
                  t("No format recorded", "कोई तरीका दर्ज नहीं", "Koi format record nahi hua")}
              </dd>
            </div>
          </dl>
          {data.journey.override === true && (
            <p className="insight-note">
              {offlineDemo
                ? "The selected synthetic support path differs from the recommendation."
                : t(
                    "You chose a different support path from the recommendation.",
                    "आपने सुझाए गए विकल्प से अलग सहायता चुनी।",
                    "Aapne recommendation se alag support path chuna.",
                  )}
            </p>
          )}
          {data.journey.format && (
            <p className="insight-muted">
              {offlineDemo
                ? t(
                    `${messages.format} is part of the fixed demo fixture; no learner lesson was saved or completed.`,
                    `${messages.format} इस स्थिर डेमो उदाहरण का हिस्सा है; कोई शिक्षार्थी पाठ सहेजा या पूरा नहीं हुआ।`,
                    `${messages.format} is fixed demo fixture ka hissa hai; koi learner lesson save ya complete nahi hua.`,
                  )
                : t(
                    "A saved format records a choice, not proof that the lesson was completed.",
                    "सहेजा गया तरीका केवल चयन दर्ज करता है, पाठ पूरा होने का प्रमाण नहीं।",
                    "Saved format sirf choice record karta hai, lesson complete hone ka proof nahi.",
                  )}
            </p>
          )}
          <h3 className="insight-subheading">
            {offlineDemo
              ? "Fixed activities shown"
              : t("Recorded guided activities", "दर्ज निर्देशित गतिविधियाँ", "Record ki gayi guided activities")}
          </h3>
          {messages.completed.length ? (
            <ul className="insight-activity-list">
              {messages.completed.map((activity, index) => (
                <li key={`${activity}-${index}`}>
                  <CheckCircle2 size={18} aria-hidden="true" /> {activity}
                </li>
              ))}
            </ul>
          ) : (
            <p className="insight-muted">
              {t(
                "No guided activity completion was recorded.",
                "किसी निर्देशित गतिविधि के पूरा होने का रिकॉर्ड नहीं है।",
                "Kisi guided activity ke complete hone ka record nahi hai.",
              )}
            </p>
          )}
          <p className="insight-note">
            {data.journey.combinedCompleted
              ? offlineDemo
                ? "Both fixed support examples are included here; this is not a learner completion record."
                : t(
                    "The combined support path has an explicit completion record.",
                    "संयुक्त सहायता मार्ग के पूरा होने का स्पष्ट रिकॉर्ड है।",
                    "Combined support path complete hone ka explicit record hai.",
                  )
              : offlineDemo
                ? "No combined support example is included in this fixture."
                : t(
                    "No combined-activity completion is recorded.",
                    "संयुक्त गतिविधि पूरी होने का रिकॉर्ड नहीं है।",
                    "Combined activity complete hone ka record nahi hai.",
                  )}
          </p>
          <p className="insight-bridgeback">
            <CheckCircle2 size={19} aria-hidden="true" />
            {offlineDemo
              ? "Fixed synthetic BridgeBack example"
              : t(
                  "Independent BridgeBack check completed",
                  "स्वतंत्र BridgeBack जाँच पूरी हुई",
                  "Independent BridgeBack check complete hua",
                )}
          </p>
        </section>
      </details>

      <details className="insight-panel panel insight-details">
        <summary>
          <span>
            {offlineDemo
              ? "View step-by-step synthetic roadmap"
              : t("View step-by-step next practice plan", "अगले अभ्यास की चरणबद्ध योजना देखें", "Agle practice ka step-by-step plan dekhein")}
          </span>
          <ChevronDown className="insight-chevron" size={18} aria-hidden="true" />
        </summary>
        <BridgePath data={data} offlineDemo={offlineDemo} />
      </details>

      <details
        id="insight-evidence"
        className="insight-panel panel insight-details"
        onToggle={(event) => setEvidenceOpen(event.currentTarget.open)}
      >
        <summary aria-expanded={evidenceOpen}>
          <span>
            {offlineDemo
              ? "Review synthetic responses and source passages"
              : t("Review answer evidence and source passages", "उत्तर के प्रमाण और स्रोत अंश देखें", "Answer evidence aur source passages dekhein")}
          </span>
          <ChevronDown className="insight-chevron" size={18} aria-hidden="true" />
        </summary>
        <p className="insight-muted">
          {offlineDemo
            ? "Fixed synthetic responses and the original educational material are shown separately. Quoted text is not translated."
            : t(
                "Learner responses and original educational material are shown separately. Quoted text is not translated.",
                "शिक्षार्थी के उत्तर और मूल शैक्षिक सामग्री अलग दिखाई गई है। उद्धृत पाठ का अनुवाद नहीं किया गया।",
                "Learner responses aur original educational material alag dikhaye gaye hain. Quote kiya text translate nahi hua.",
              )}
        </p>
        <AttemptEvidence
          attempt={data.baseline}
          label={messages.baselineLabel}
          language={data.language}
          offlineDemo={offlineDemo}
        />
        <AttemptEvidence
          attempt={data.reassessment}
          label={messages.reassessmentLabel}
          language={data.language}
          offlineDemo={offlineDemo}
        />
        <section className="insight-source-list" aria-labelledby="source-heading">
          <h3 id="source-heading">
            {t("Original educational source", "मूल शैक्षिक स्रोत", "Original educational source")}
          </h3>
          {sourceQuotes.length ? (
            sourceQuotes.map((quote, index) => (
              <SourceTrace
                key={`${index}-${quote.length}`}
                english
                language={data.language}
                page={data.sourcePage ?? undefined}
                title={data.sourceTitle ?? undefined}
                provenance="bhashabridge_demo"
                source={{
                  id: data.sourceId,
                  quote,
                  term: data.topic,
                  title: data.sourceTitle ?? undefined,
                }}
              />
            ))
          ) : (
            <p className="insight-muted">
              {t(
                "No verified original source passage is available in this record.",
                "इस रिकॉर्ड में सत्यापित मूल स्रोत अंश उपलब्ध नहीं है।",
                "Is record mein verified original source passage available nahi hai.",
              )}
            </p>
          )}
        </section>
      </details>
    </>
  );
}

export default function InsightsView({
  offlineData,
  offlineDemo = false,
}: {
  offlineData?: CompleteInsights;
  offlineDemo?: boolean;
} = {}) {
  const [screen, setScreen] = useState<Screen>(() =>
    offlineData ? { kind: "ready", data: offlineData } : { kind: "loading" },
  );
  const activeRequest = useRef<AbortController | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const initialFocus = useRef(true);

  const load = useCallback(async () => {
    activeRequest.current?.abort();
    const controller = new AbortController();
    activeRequest.current = controller;
    setScreen({ kind: "loading" });
    try {
      const data = await readInsights(controller.signal);
      if (!controller.signal.aborted) setScreen({ kind: "ready", data });
    } catch (error) {
      if (controller.signal.aborted) return;
      const failure =
        error instanceof InsightsLoadError ? error.failure : "network";
      const language =
        error instanceof InsightsLoadError ? error.language ?? "en" : "en";
      setScreen({ kind: "error", failure, language });
    }
  }, []);

  useEffect(() => {
    if (offlineData) return;
    const timer = window.setTimeout(() => void load(), 0);
    const cleanup = protectHistory();
    return () => {
      window.clearTimeout(timer);
      activeRequest.current?.abort();
      cleanup();
    };
  }, [load, offlineData]);

  useEffect(() => {
    if (screen.kind !== "loading" && initialFocus.current) {
      heading.current?.focus();
      initialFocus.current = false;
    }
  }, [screen.kind]);

  const language =
    screen.kind === "ready"
      ? screen.data.language
      : screen.kind === "error"
        ? screen.language
        : "en";
  const { t } = feedback(language);
  const title = t("Learning Insights", "सीखने की जानकारी", "Learning Insights");

  return (
    <section
      className="wrap insights-page"
      lang={language === "hi" ? "hi" : "en"}
      aria-busy={screen.kind === "loading"}
    >
      <p className="eyebrow">
        {offlineDemo
          ? "OFFLINE SYNTHETIC WALKTHROUGH · FIXED EXAMPLE"
          : t("BridgeCheck → BridgeBack", "BridgeCheck → BridgeBack", "BridgeCheck → BridgeBack")}
      </p>
      <h1 ref={heading} tabIndex={-1}>
        {title}
      </h1>
      {screen.kind === "loading" ? (
        <PanelSkeleton
          label={t(
            "Loading your saved learning journey…",
            "आपकी सहेजी हुई सीखने की यात्रा लोड हो रही है…",
            "Aapki saved learning journey load ho rahi hai…",
          )}
          rows={4}
        />
      ) : screen.kind === "error" ? (
        <div className="insight-panel panel">
          <Feedback state="error">{errorMessage(language, screen.failure)}</Feedback>
          <div className="insight-actions">
            {screen.failure === "missing_session" ||
            screen.failure === "expired_session" ? (
              <Button asChild>
                <Link href="/learn">
                  {t("Start a new check", "नई जाँच शुरू करें", "Naya check shuru karein")}
                  <ArrowRight size={17} aria-hidden="true" />
                </Link>
              </Button>
            ) : (
              <Button onClick={() => void load()}>
                {t("Retry loading", "फिर से लोड करें", "Dobara load karein")}
              </Button>
            )}
            <Link className="underline" href="/">
              {t("Return to home", "मुखपृष्ठ पर लौटें", "Home par lautein")}
            </Link>
          </div>
        </div>
      ) : screen.data.state === "complete" ? (
        <CompleteView data={screen.data} offlineDemo={offlineDemo} />
      ) : (
        <div className="insight-panel panel insight-state">
          <h2>
            {t(
              "This journey is not ready to compare",
              "इस यात्रा की तुलना अभी उपलब्ध नहीं है",
              "Is journey ka comparison abhi ready nahi hai",
            )}
          </h2>
          <p>{statusMessage(language, screen.data.state)}</p>
          <Button asChild>
            <Link href="/learn/resume">
              {t("Return to your session", "अपने सत्र पर लौटें", "Apne session par lautein")}
              <ArrowRight size={17} aria-hidden="true" />
            </Link>
          </Button>
        </div>
      )}
    </section>
  );
}
