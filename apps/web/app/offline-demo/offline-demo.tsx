"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, ChevronDown, RotateCcw } from "lucide-react";
import { SourceTrace } from "../learn/check/results";
import { feedback } from "../learn/check/feedback";
import { DerivativeSimulation, OsmosisSimulation } from "../learn/lesson/simulations";
import type { Language } from "../learn/api";
import { Button, Feedback } from "../ui";
import InsightsView, { parseInsights } from "../learn/insights/view";
import type { CompleteInsights } from "../learn/insights/contracts";
import "./offline-demo.css";

const LABEL = "OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT";
const TOPICS = [
  "osmosis",
  "derivative",
  "ohms_law",
  "limiting_reactant",
] as const;
const LANGUAGES = ["en", "hi", "hinglish"] as const;
const OUTCOMES = [
  "UNDERSTANDING_DEMONSTRATED",
  "LIKELY_LANGUAGE_GAP",
  "POSSIBLE_CONCEPT_GAP",
  "POSSIBLE_MIXED_GAP",
  "INCONCLUSIVE",
] as const;
const SCORES = [0, 1, 2, null] as const;

type Topic = (typeof TOPICS)[number];
type Stage = "bridgecheck" | "intervention" | "bridgeback" | "insights";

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

type OfflineLessonData = {
  kicker: string;
  title: string;
  paragraphs: string[];
  definition: string;
  worked: string[];
  terms: [string, string][];
  reflectionQuestion: string;
  reflectionAnswer: string;
};

type OfflineDemoData = {
  label: typeof LABEL;
  topic: Topic;
  language: Language;
  status: "active" | "candidate_offline_only";
  statusLabel: string;
  subjectTitle: string;
  term: string;
  source: { id: string; title: string; page: number; quote: string };
  bridgecheck: OfflineAttempt;
  bridgeback: OfflineAttempt;
  intervention: {
    choice: string;
    format: "story" | "visual" | "steps";
    completed: string[];
  };
  lesson: OfflineLessonData;
  insights: CompleteInsights;
};

const TOPIC_OPTIONS: {
  id: Topic;
  label: Record<Language, string>;
  candidate?: boolean;
}[] = [
  {
    id: "osmosis",
    label: { en: "Biology · Osmosis", hi: "जीव विज्ञान · परासरण", hinglish: "Biology · Osmosis" },
  },
  {
    id: "derivative",
    label: { en: "Mathematics · Derivative", hi: "गणित · अवकलज", hinglish: "Math · Derivative" },
  },
  {
    id: "ohms_law",
    label: { en: "Physics · Ohm's law", hi: "भौतिकी · ओम का नियम", hinglish: "Physics · Ohm's law" },
    candidate: true,
  },
  {
    id: "limiting_reactant",
    label: {
      en: "Chemistry · Limiting reactant",
      hi: "रसायन · सीमांत अभिकारक",
      hinglish: "Chemistry · Limiting reactant",
    },
    candidate: true,
  },
];

const LANG_OPTIONS: { id: Language; label: string }[] = [
  { id: "en", label: "English" },
  { id: "hi", label: "हिन्दी" },
  { id: "hinglish", label: "Hinglish" },
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isScore(value: unknown): value is 0 | 1 | 2 | null {
  return SCORES.includes(value as (typeof SCORES)[number]);
}

function isTopic(value: unknown): value is Topic {
  return typeof value === "string" && TOPICS.includes(value as Topic);
}

function isLanguage(value: unknown): value is Language {
  return typeof value === "string" && LANGUAGES.includes(value as Language);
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

function parseLesson(value: unknown): OfflineLessonData {
  if (
    !isRecord(value) ||
    typeof value.kicker !== "string" ||
    typeof value.title !== "string" ||
    !Array.isArray(value.paragraphs) ||
    !value.paragraphs.every((item) => typeof item === "string") ||
    typeof value.definition !== "string" ||
    !Array.isArray(value.worked) ||
    !value.worked.every((item) => typeof item === "string") ||
    !Array.isArray(value.terms) ||
    !value.terms.every(
      (item) =>
        Array.isArray(item) &&
        item.length === 2 &&
        typeof item[0] === "string" &&
        typeof item[1] === "string",
    ) ||
    typeof value.reflectionQuestion !== "string" ||
    typeof value.reflectionAnswer !== "string"
  )
    throw new Error("offline_demo_invalid");
  return {
    kicker: value.kicker,
    title: value.title,
    paragraphs: value.paragraphs,
    definition: value.definition,
    worked: value.worked,
    terms: value.terms as [string, string][],
    reflectionQuestion: value.reflectionQuestion,
    reflectionAnswer: value.reflectionAnswer,
  };
}

function parseDemo(value: unknown): OfflineDemoData {
  if (
    !isRecord(value) ||
    value.label !== LABEL ||
    !isTopic(value.topic) ||
    !isLanguage(value.language) ||
    (value.status !== "active" && value.status !== "candidate_offline_only") ||
    typeof value.statusLabel !== "string" ||
    typeof value.subjectTitle !== "string" ||
    typeof value.term !== "string" ||
    !isRecord(value.source) ||
    typeof value.source.id !== "string" ||
    typeof value.source.title !== "string" ||
    value.source.page !== 1 ||
    typeof value.source.quote !== "string" ||
    !isRecord(value.intervention) ||
    typeof value.intervention.choice !== "string" ||
    (value.intervention.format !== "story" &&
      value.intervention.format !== "visual" &&
      value.intervention.format !== "steps") ||
    !Array.isArray(value.intervention.completed) ||
    !value.intervention.completed.every((item) => typeof item === "string")
  )
    throw new Error("offline_demo_invalid");
  const bridgecheck = parseAttempt(value.bridgecheck);
  const bridgeback = parseAttempt(value.bridgeback);
  const lesson = parseLesson(value.lesson);
  const insights = parseInsights(value.insights);
  if (insights.state !== "complete") throw new Error("offline_demo_invalid");
  if (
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
    topic: value.topic,
    language: value.language,
    status: value.status,
    statusLabel: value.statusLabel,
    subjectTitle: value.subjectTitle,
    term: value.term,
    source: {
      id: value.source.id,
      title: value.source.title,
      page: 1,
      quote: value.source.quote,
    },
    bridgecheck,
    bridgeback,
    intervention: {
      choice: value.intervention.choice,
      format: value.intervention.format,
      completed: value.intervention.completed,
    },
    lesson,
    insights,
  };
}

function AttemptCard({
  title,
  attempt,
  source,
  language,
  term,
}: {
  title: string;
  attempt: OfflineAttempt;
  source: OfflineDemoData["source"];
  language: Language;
  term: string;
}) {
  const { outcomes, levels, t } = feedback(language);
  const outcomeLabel =
    attempt.finding.outcome === "UNDERSTANDING_DEMONSTRATED"
      ? t(
          "The synthetic response fits the idea and its English term.",
          "यह सिंथेटिक उत्तर विचार और उसके अंग्रेज़ी शब्द, दोनों से मेल खाता है।",
          "Yeh synthetic response idea aur uske English term dono se fit baithta hai.",
        )
      : outcomes[attempt.finding.outcome];
  const outcomeTitle =
    attempt.finding.outcome === "UNDERSTANDING_DEMONSTRATED"
      ? t("Understanding demonstrated", "समझ प्रमाणित", "Samajh demonstrated")
      : attempt.finding.outcome === "POSSIBLE_MIXED_GAP"
        ? t("Possible mixed gap", "संभावित मिश्रित अंतर", "Possible mixed gap")
        : attempt.finding.outcome === "POSSIBLE_CONCEPT_GAP"
          ? t("Possible concept gap", "संभावित अवधारणा अंतर", "Possible concept gap")
          : attempt.finding.outcome === "LIKELY_LANGUAGE_GAP"
            ? t("Likely language gap", "संभावित भाषा अंतर", "Likely language gap")
            : t("Inconclusive", "अनिर्णायक", "Inconclusive");
  return (
    <section className="panel space-y-4">
      <h2>{title}</h2>
      <p className="prompt" dir="auto">{attempt.prompt}</p>
      <div className="grid gap-4 md:grid-cols-2">
        {(
          [
            [
              t("Conceptual reasoning", "अवधारणा तर्क", "Conceptual reasoning"),
              attempt.responses.application,
              attempt.finding.concept.score,
            ],
            [
              t("English terminology", "अंग्रेज़ी शब्दावली", "English terminology"),
              attempt.responses.terminology,
              attempt.finding.terminology.score,
            ],
          ] as const
        ).map(([axis, response, score]) => (
          <article className="panel" key={axis}>
            <h3>{axis}</h3>
            <small>
              {t(
                "Synthetic learner response",
                "सिंथेटिक शिक्षार्थी उत्तर",
                "Synthetic learner response",
              )}
            </small>
            <blockquote dir="auto">{response}</blockquote>
            <p className={"offline-score" + (score === null ? " is-unknown" : ` score-${score}`)}>
              <strong>
                {score === null
                  ? t("Not scored", "अंक नहीं", "Score nahi")
                  : `${score} / 2`}
              </strong>
              <span>{levels[score ?? 3]}</span>
            </p>
          </article>
        ))}
      </div>
      <div
        className="offline-outcome"
        aria-label={t(
          "Synthetic diagnostic outcome",
          "सिंथेटिक निदान परिणाम",
          "Synthetic diagnostic outcome",
        )}
      >
        <span>
          {t("Diagnostic outcome", "निदान परिणाम", "Diagnostic outcome")}
        </span>
        <strong>{outcomeTitle}</strong>
        <p>{outcomeLabel}</p>
      </div>
      <SourceTrace
        language={language}
        title={source.title}
        page={source.page}
        source={{ id: source.id, quote: source.quote, term }}
        provenance="bhashabridge_demo"
      />
      <small>
        {t(
          "Fixed synthetic answer · not an individual learner assessment",
          "स्थिर सिंथेटिक उत्तर · किसी व्यक्तिगत शिक्षार्थी का आकलन नहीं",
          "Fixed synthetic answer · kisi individual learner ka assessment nahi",
        )}
      </small>
    </section>
  );
}

type LessonControl = "definition" | "worked" | "terms";

function OfflineLesson({
  lesson,
  source,
  language,
  term,
  topic,
  intervention,
  revealed,
  onRevealChange,
}: {
  lesson: OfflineLessonData;
  source: OfflineDemoData["source"];
  language: Language;
  term: string;
  topic: Topic;
  intervention: OfflineDemoData["intervention"];
  revealed: boolean;
  onRevealChange: (revealed: boolean) => void;
}) {
  const { t } = feedback(language);
  const isTermOnly = intervention.choice === "term_only";
  const isVisual = intervention.format === "visual";
  const isSteps = intervention.format === "steps";
  const showRecall = intervention.choice === "term_only" || intervention.choice === "both";
  const [stepIdx, setStepIdx] = useState(0);
  const [open, setOpen] = useState<Record<LessonControl, boolean>>({
    definition: false,
    worked: !isTermOnly,
    terms: isTermOnly,
  });
  const totalSteps = lesson.paragraphs.length;
  const concealTerm = isTermOnly && !revealed;
  const maskTerm = (text: string) => {
    if (!concealTerm) return text;
    const escaped = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return text.replace(new RegExp(escaped, "gi"), "_____");
  };
  const sections: {
    id: LessonControl;
    title: string;
    content: React.ReactNode;
  }[] = isTermOnly
    ? [
        {
          id: "terms",
          title: t("Related terms", "संबंधित शब्द", "Related terms"),
          content: (
            <ul className="offline-terms">
              {lesson.terms
                .filter(([name]) => !concealTerm || !name.toLowerCase().includes(term.toLowerCase()))
                .map(([name, desc]) => (
                  <li key={name} dir="auto">
                    <strong>{name}:</strong> {maskTerm(desc)}
                  </li>
                ))}
            </ul>
          ),
        },
        {
          id: "definition",
          title: t("Definition", "परिभाषा", "Definition"),
          content: <p dir="auto">{maskTerm(lesson.definition)}</p>,
        },
      ]
    : [
        {
          id: "definition",
          title: t("Definition", "परिभाषा", "Definition"),
          content: <p dir="auto">{lesson.definition}</p>,
        },
        {
          id: "worked",
          title: t("Worked example", "हल किया गया उदाहरण", "Worked example"),
          content: (
            <>
              {lesson.worked.map((line, idx) => (
                <p key={idx} dir="auto">{line}</p>
              ))}
            </>
          ),
        },
        {
          id: "terms",
          title: t("Related terms", "संबंधित शब्द", "Related terms"),
          content: (
            <ul className="offline-terms">
              {lesson.terms.map(([name, desc]) => (
                <li key={name} dir="auto">
                  <strong>{name}:</strong> {desc}
                </li>
              ))}
            </ul>
          ),
        },
      ];

  return (
    <section
      className="offline-lesson panel"
      aria-labelledby="offline-story-title"
      data-intervention-choice={intervention.choice}
      data-intervention-format={intervention.format}
    >
      <div className="offline-story">
        <p className="offline-kicker">
          {isTermOnly
            ? t("TermBridge · Vocabulary focus", "TermBridge · शब्दावली अभ्यास", "TermBridge · Vocabulary focus")
            : lesson.kicker}
        </p>
        <h2 id="offline-story-title" dir="auto">
          {isTermOnly
            ? revealed
              ? t(`English technical term: ${term}`, `अंग्रेज़ी तकनीकी शब्द: ${term}`, `English technical term: ${term}`)
              : t("Identify the English technical term", "अंग्रेज़ी तकनीकी शब्द पहचानें", "English technical term pehchanein")
            : lesson.title}
        </h2>
        {!isTermOnly &&
          (isVisual ? (
            <div className="offline-visual-guide">
              {topic === "osmosis" && <OsmosisSimulation language={language} />}
              {topic === "derivative" && <DerivativeSimulation language={language} />}
              {topic === "ohms_law" && (
                <svg
                  className="sim-svg"
                  data-testid="visual-ohms-law"
                  viewBox="0 0 380 176"
                  role="img"
                  aria-label={t(
                    "Closed circuit practice example: 15 V voltage source connected to a 3 Ω resistor, driving current I = V / R = 15 / 3 = 5 A clockwise.",
                    "बंद परिपथ अभ्यास उदाहरण: 15 V वोल्टता स्रोत 3 Ω प्रतिरोधक से जुड़ा है, जिससे I = V / R = 15 / 3 = 5 A धारा बहती है।",
                    "Closed circuit practice example: 15 V voltage source 3 Ω resistor se juda hai, isse I = V / R = 15 / 3 = 5 A current behta hai.",
                  )}
                >
                  {/* Closed wire loop */}
                  <rect x="64" y="34" width="252" height="106" rx="14" fill="none" stroke="#10243b" strokeWidth="3" />
                  {/* Voltage source (left side) */}
                  <rect x="44" y="64" width="40" height="46" rx="8" fill="#e6f6f2" stroke="#087f78" strokeWidth="2.5" />
                  <line x1="54" y1="80" x2="74" y2="80" stroke="#075b53" strokeWidth="3" />
                  <line x1="58" y1="92" x2="70" y2="92" stroke="#075b53" strokeWidth="3" />
                  <rect x="34" y="42" width="60" height="17" rx="4" fill="#fff" />
                  <text x="64" y="54" textAnchor="middle" fill="#075b53" fontSize="11" fontWeight="700">V = 15 V</text>
                  <rect x="36" y="114" width="56" height="16" rx="4" fill="#fff" />
                  <text x="64" y="126" textAnchor="middle" fill="#42566b" fontSize="10" fontWeight="600">
                    {t("Source", "स्रोत", "Source")}
                  </text>
                  {/* Resistor (right side) */}
                  <rect x="294" y="64" width="44" height="46" rx="8" fill="#fff4df" stroke="#c98110" strokeWidth="2.5" />
                  <polyline points="304,74 328,79 304,86 328,93 304,100" fill="none" stroke="#8a5200" strokeWidth="2.5" strokeLinejoin="round" />
                  <rect x="286" y="42" width="60" height="17" rx="4" fill="#fff" />
                  <text x="316" y="54" textAnchor="middle" fill="#8a5200" fontSize="11" fontWeight="700">R = 3 Ω</text>
                  <rect x="284" y="114" width="64" height="16" rx="4" fill="#fff" />
                  <text x="316" y="126" textAnchor="middle" fill="#42566b" fontSize="10" fontWeight="600">
                    {t("Resistor", "प्रतिरोधक", "Resistor")}
                  </text>
                  {/* Current direction arrow (top wire) */}
                  <line x1="145" y1="22" x2="230" y2="22" stroke="#087f78" strokeWidth="3" strokeLinecap="round" />
                  <polygon points="236,22 224,16 224,28" fill="#087f78" />
                  <text x="190" y="14" textAnchor="middle" fill="#075b53" fontSize="11.5" fontWeight="750">
                    {t("Current I = V / R = 5 A", "धारा I = V / R = 5 A", "Current I = V / R = 5 A")}
                  </text>
                  {/* Center practice note */}
                  <text x="190" y="84" textAnchor="middle" fill="#10243b" fontSize="13.5" fontWeight="800">V = I × R</text>
                  <text x="190" y="102" textAnchor="middle" fill="#42566b" fontSize="10.5" fontWeight="600">
                    {t("Practice circuit · constant T", "अभ्यास परिपथ · स्थिर ताप", "Practice circuit · constant T")}
                  </text>
                  <text x="190" y="162" textAnchor="middle" fill="#42566b" fontSize="10.5" fontWeight="600">
                    {t("I = 15 V ÷ 3 Ω = 5 A  (not 15 × 3)", "I = 15 V ÷ 3 Ω = 5 A  (15 × 3 नहीं)", "I = 15 V ÷ 3 Ω = 5 A  (15 × 3 nahi)")}
                  </text>
                </svg>
              )}
              {topic === "limiting_reactant" && (
                <svg
                  className="sim-svg"
                  data-testid="visual-limiting-reactant"
                  viewBox="0 0 380 184"
                  role="img"
                  aria-label={t(
                    "Practice equation CH4 + 2O2 → CO2 + 2H2O. With 2 mol CH4 (2 ÷ 1 = 2) and 3 mol O2 (3 ÷ 2 = 1.5), O2 has the smaller ratio and is limiting. With 2 mol CH4 and 4 mol O2, both ratios equal 2 (exact tie).",
                    "अभ्यास समीकरण CH4 + 2O2 → CO2 + 2H2O। 2 mol CH4 (2 ÷ 1 = 2) और 3 mol O2 (3 ÷ 2 = 1.5) में O2 का अनुपात छोटा है, इसलिए O2 सीमांत है। 2 mol CH4 और 4 mol O2 होने पर दोनों अनुपात बराबर 2 होते हैं (सटीक बराबरी)।",
                    "Practice equation CH4 + 2O2 → CO2 + 2H2O. 2 mol CH4 (2 ÷ 1 = 2) aur 3 mol O2 (3 ÷ 2 = 1.5) mein O2 ka ratio chhota hai, isliye O2 limiting hai. 2 mol CH4 aur 4 mol O2 par dono ratio 2 hote hain (exact tie).",
                  )}
                >
                  <rect x="14" y="12" width="352" height="160" rx="14" fill="#f8fcfc" stroke="#bcdbd6" strokeWidth="1.5" />
                  <text x="190" y="34" textAnchor="middle" fill="#10243b" fontSize="13" fontWeight="800">
                    {t("Practice: CH4 + 2O2 → CO2 + 2H2O", "अभ्यास: CH4 + 2O2 → CO2 + 2H2O", "Practice: CH4 + 2O2 → CO2 + 2H2O")}
                  </text>
                  {/* CH4 bar: 2 / 1 = 2.0 */}
                  <text x="28" y="64" fill="#10243b" fontSize="11.5" fontWeight="700">CH4: 2 mol ÷ 1 = 2.0</text>
                  <rect x="28" y="72" width="200" height="18" rx="6" fill="#e1ecef" />
                  <rect x="28" y="72" width="180" height="18" rx="6" fill="#5b4ec4" />
                  <text x="238" y="85" fill="#493c91" fontSize="11" fontWeight="700">
                    {t("Excess", "अतिरिक्त", "Excess")}
                  </text>
                  {/* O2 bar: 3 / 2 = 1.5 */}
                  <text x="28" y="114" fill="#10243b" fontSize="11.5" fontWeight="700">O2: 3 mol ÷ 2 = 1.5</text>
                  <rect x="28" y="122" width="200" height="18" rx="6" fill="#e1ecef" />
                  <rect x="28" y="122" width="135" height="18" rx="6" fill="#087f78" />
                  <text x="238" y="135" fill="#075b53" fontSize="11" fontWeight="700">
                    {t("Limiting (smaller)", "सीमांत (छोटा)", "Limiting (chhota)")}
                  </text>
                  {/* Exact tie comparison note */}
                  <text x="190" y="160" textAnchor="middle" fill="#42566b" fontSize="10.5" fontWeight="600">
                    {t("Exact tie check: 2 mol CH4 & 4 mol O2 → both ratios = 2.0", "बराबरी जाँच: 2 mol CH4 व 4 mol O2 → दोनों अनुपात = 2.0", "Exact tie check: 2 mol CH4 & 4 mol O2 → dono ratio = 2.0")}
                  </text>
                </svg>
              )}
              <p dir="auto">{lesson.paragraphs[0]}</p>
            </div>
          ) : totalSteps > 1 ? (
            <div className={isSteps ? "offline-step-deck is-steps" : "offline-step-deck"}>
              <div className="offline-step-meta">
                <span>
                  {isSteps
                    ? t(`Step ${stepIdx + 1} of ${totalSteps}`, `चरण ${stepIdx + 1} / ${totalSteps}`, `Step ${stepIdx + 1} / ${totalSteps}`)
                    : t(`Part ${stepIdx + 1} of ${totalSteps}`, `भाग ${stepIdx + 1} / ${totalSteps}`, `Part ${stepIdx + 1} / ${totalSteps}`)}
                </span>
                <div className="offline-step-dots" aria-hidden="true">
                  {lesson.paragraphs.map((_, idx) => (
                    <span
                      key={idx}
                      className={idx === stepIdx ? "is-active" : undefined}
                    />
                  ))}
                </div>
              </div>
              <p dir="auto" aria-live="polite">
                {lesson.paragraphs[Math.min(stepIdx, totalSteps - 1)]}
              </p>
              <div className="offline-step-actions">
                <button
                  type="button"
                  className="offline-chip"
                  disabled={stepIdx === 0}
                  onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
                >
                  <ArrowLeft size={14} aria-hidden="true" />
                  {t("Previous", "पिछला", "Pichhla")}
                </button>
                {stepIdx < totalSteps - 1 ? (
                  <button
                    type="button"
                    className="offline-chip is-primary"
                    onClick={() => setStepIdx((i) => Math.min(totalSteps - 1, i + 1))}
                  >
                    {isSteps
                      ? t("Next step", "अगला चरण", "Agla step")
                      : t("Next part", "अगला भाग", "Agla part")}
                    <ArrowRight size={14} aria-hidden="true" />
                  </button>
                ) : (
                  <button
                    type="button"
                    className="offline-chip"
                    onClick={() => setStepIdx(0)}
                  >
                    <RotateCcw size={14} aria-hidden="true" />
                    {t("Replay", "दोबारा देखें", "Replay")}
                  </button>
                )}
              </div>
            </div>
          ) : (
            lesson.paragraphs.map((paragraph, idx) => (
              <p key={idx} dir="auto">{paragraph}</p>
            ))
          ))}
      </div>

      {showRecall && (
        <div className="offline-recall-card" aria-label={t("Quick term recall", "त्वरित शब्द अभ्यास", "Quick term recall")}>
          <div>
            <span className="offline-control-label">
              {t("Recall before reveal · local only", "पहले याद करें, फिर देखें · केवल स्थानीय", "Pehle yaad karein, phir dekhein · local only")}
            </span>
            <p>
              {revealed
                ? t(
                    `English technical term: ${term}`,
                    `अंग्रेज़ी तकनीकी शब्द: ${term}`,
                    `English technical term: ${term}`,
                  )
                : t(
                    "Before opening BridgeBack, can you name the English technical term for this idea?",
                    "BridgeBack खोलने से पहले, क्या आप इस विचार का अंग्रेज़ी तकनीकी शब्द याद कर सकते हैं?",
                    "BridgeBack kholne se pehle, kya aap is idea ka English technical term yaad kar sakte hain?",
                  )}
            </p>
          </div>
          <button
            type="button"
            className="offline-chip"
            aria-expanded={revealed}
            onClick={() => onRevealChange(!revealed)}
          >
            {revealed
              ? t("Hide term", "शब्द छिपाएँ", "Term chhipayein")
              : t("Reveal term", "शब्द देखें", "Term dekhein")}
          </button>
        </div>
      )}

      <div
        className="offline-learning-tools"
        aria-label={t("Fixed learning content", "स्थिर शिक्षण सामग्री", "Fixed learning content")}
      >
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

      {!concealTerm && (
        <details className="offline-reflection">
          <summary dir="auto">{lesson.reflectionQuestion}</summary>
          <p dir="auto">{lesson.reflectionAnswer}</p>
        </details>
      )}

      <div className="offline-source">
        <h3>
          {t(
            "Separate source reference",
            "अलग स्रोत संदर्भ",
            "Separate source reference",
          )}
        </h3>
        <p>
          {t(
            "This source disclosure is independent of the Definition, Worked example, and Related terms controls above.",
            "यह स्रोत संदर्भ ऊपर दिए गए परिभाषा, उदाहरण और संबंधित शब्द नियंत्रणों से स्वतंत्र है।",
            "Yeh source disclosure upar diye Definition, Worked example aur Related terms se independent hai.",
          )}
        </p>
        {concealTerm ? (
          <p className="offline-controls-note">
            {t(
              "SourceTrace is hidden until the English term above is revealed.",
              "ऊपर दिया अंग्रेज़ी शब्द देखने तक SourceTrace छिपा रहता है।",
              "Upar wala English term reveal karne tak SourceTrace hidden rahega.",
            )}
          </p>
        ) : (
          <SourceTrace
            language={language}
            title={source.title}
            page={source.page}
            source={{ id: source.id, quote: source.quote, term }}
            provenance="bhashabridge_demo"
          />
        )}
      </div>
    </section>
  );
}

export default function OfflineDemo({ restricted }: { restricted: boolean }) {
  const [topic, setTopic] = useState<Topic>("osmosis");
  const [lang, setLang] = useState<Language>("en");
  const [data, setData] = useState<OfflineDemoData>();
  const [stage, setStage] = useState<Stage>("bridgecheck");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [termRevealed, setTermRevealed] = useState(false);
  const requestIdRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);
  const stageHeadingRef = useRef<HTMLHeadingElement | null>(null);
  const userNavigatedRef = useRef(false);

  const load = useCallback(async (selectedTopic: Topic, selectedLang: Language) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    const reqId = ++requestIdRef.current;

    setBusy(true);
    setError("");
    const query =
      selectedTopic === "osmosis" && selectedLang === "en"
        ? ""
        : `?topic=${encodeURIComponent(selectedTopic)}&lang=${encodeURIComponent(selectedLang)}`;

    try {
      const response = await fetch(`/api/offline-demo${query}`, {
        cache: "no-store",
        signal: AbortSignal.any
          ? AbortSignal.any([controller.signal, AbortSignal.timeout(10000)])
          : controller.signal,
      });
      if (!response.ok) throw new Error("offline_demo_unavailable");
      const parsed = parseDemo(await response.json());
      if (reqId !== requestIdRef.current || controller.signal.aborted) return;
      setData(parsed);
    } catch (err) {
      if (controller.signal.aborted || reqId !== requestIdRef.current) return;
      setData(undefined);
      setError(
        err instanceof Error && err.message === "offline_demo_fixture_mismatch"
          ? "mismatch"
          : "unavailable",
      );
    } finally {
      if (reqId === requestIdRef.current) setBusy(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(topic, lang), 0);
    return () => {
      window.clearTimeout(timer);
      abortRef.current?.abort();
    };
  }, [load, topic, lang]);

  useEffect(() => {
    if (!userNavigatedRef.current) return;
    userNavigatedRef.current = false;
    const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    stageHeadingRef.current?.focus();
    stageHeadingRef.current?.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
  }, [stage]);

  const goStage = (next: Stage) => {
    if (next !== "intervention") setTermRevealed(false);
    userNavigatedRef.current = true;
    setStage(next);
  };

  const resetWalkthrough = () => {
    setTermRevealed(false);
    userNavigatedRef.current = true;
    setStage("bridgecheck");
  };

  const selectTopic = (next: Topic) => {
    if (next === topic) return;
    setTermRevealed(false);
    userNavigatedRef.current = false;
    setStage("bridgecheck");
    setTopic(next);
  };

  const selectLang = (next: Language) => {
    if (next === lang) return;
    setTermRevealed(false);
    userNavigatedRef.current = false;
    setStage("bridgecheck");
    setLang(next);
  };

  const activeLang = data?.language ?? lang;
  const { t } = feedback(activeLang);

  const stageNames: [Stage, string, string][] = [
    ["bridgecheck", "BridgeCheck", "1"],
    ["intervention", t("Intervention", "सहायता पाठ", "Intervention"), "2"],
    ["bridgeback", "BridgeBack", "3"],
    ["insights", t("Learning Insights", "सीखने की जानकारी", "Learning Insights"), "4"],
  ];

  const recallSubject = stage === "intervention" && data?.intervention.choice === "term_only"
    ? data.subjectTitle : null;
  const concealedRecallSubject = recallSubject !== null && !termRevealed;
  const subjectLabel = concealedRecallSubject
    ? t("Selected subject · answer concealed", "चुना विषय · शब्द छिपा है", "Selected subject · answer chhupa hua")
    : recallSubject ?? TOPIC_OPTIONS.find((o) => o.id === topic)?.label[lang];
  const isCandidate =
    data?.status === "candidate_offline_only" ||
    topic === "ohms_law" ||
    topic === "limiting_reactant";

  return (
    <section
      className="offline-demo wrap"
      lang={activeLang === "hi" ? "hi" : "en"}
    >
      <aside className="offline-demo-banner" role="note" aria-label={LABEL}>
        <div>
          <strong>{LABEL}</strong>
          <p>
            {t(
              "Fixed synthetic examples only. No learner input is collected or scored, and nothing is saved.",
              "केवल स्थिर सिंथेटिक उदाहरण। कोई शिक्षार्थी उत्तर संग्रहीत या मूल्यांकित नहीं होता।",
              "Sirf fixed synthetic examples. Koi learner input collect ya score nahi hota.",
            )}
          </p>
        </div>
        {restricted ? (
          <p>{t(
            "Live AI, uploads and saved sessions are unavailable in this demo.",
            "इस डेमो में लाइव एआई, अपलोड और सत्र सहेजने की सुविधा उपलब्ध नहीं है।",
            "Is demo mein live AI, uploads aur session save karna available nahi hai.",
          )}</p>
        ) : <Link className="offline-live-link" href="/learn">
          {t(
            "Leave demo · open live learning",
            "डेमो छोड़ें · मुख्य कार्यस्थल खोलें",
            "Demo chhodein · workspace kholein",
          )}
        </Link>}
      </aside>

      <details className="offline-controls panel" open aria-label="Demo subject and language selectors">
        <summary className="offline-controls-summary">
          <span>
            {t("Switch synthetic example", "सिंथेटिक उदाहरण बदलें", "Synthetic example badlein")}:{" "}
            <strong>
              {subjectLabel} ·{" "}
              {LANG_OPTIONS.find((o) => o.id === lang)?.label}
            </strong>
          </span>
          <ChevronDown size={18} aria-hidden="true" />
        </summary>
        <div className="offline-controls-body">
          <div className="offline-control-group">
            <span className="offline-control-label">
              {t("Subject", "विषय", "Subject")}
            </span>
            <div className="offline-chip-row" role="group" aria-label="Select subject">
              {TOPIC_OPTIONS.map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  className="offline-chip"
                  aria-pressed={topic === opt.id}
                  onClick={() => selectTopic(opt.id)}
                >
                  <span>{topic === opt.id && recallSubject ? subjectLabel : opt.label[lang]}</span>
                  {opt.candidate && (
                    <em className="offline-chip-tag">
                      {t("Candidate", "उम्मीदवार", "Candidate")}
                    </em>
                  )}
                </button>
              ))}
            </div>
          </div>
          <div className="offline-control-group">
            <span className="offline-control-label">
              {t("Language", "भाषा", "Language")}
            </span>
            <div className="offline-chip-row" role="group" aria-label="Select language">
              {LANG_OPTIONS.map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  className="offline-chip"
                  aria-pressed={lang === opt.id}
                  onClick={() => selectLang(opt.id)}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>
          <p className="offline-controls-note">
            {t(
              "Each subject and language combination represents a separate fixed synthetic learner — switching loads a different independent example.",
              "प्रत्येक विषय और भाषा संयोजन एक अलग स्थिर सिंथेटिक शिक्षार्थी को दर्शाता है — बदलने पर एक अलग स्वतंत्र उदाहरण लोड होता है।",
              "Har subject aur language combination ek alag fixed synthetic learner ko dikhata hai — switch karne par naya independent example load hota hai.",
            )}
          </p>
          {isCandidate && (
            <p className="offline-candidate-badge" role="status">
              <strong>
                {t(
                  "Offline accepted · Not production-approved",
                  "ऑफ़लाइन स्वीकृत · उत्पादन के लिए अनुमोदित नहीं",
                  "Offline accepted · Production-approved nahi",
                )}
              </strong>{" "}
              <span>
                {t(
                  "This subject stays behind dev/test-only gates in live workspaces pending educator sign-off and live QA.",
                  "यह विषय शिक्षक अनुमोदन और लाइव QA तक उत्पादन से बाहर सुरक्षित है।",
                  "Yeh subject educator sign-off aur live QA tak prod-gated hai.",
                )}
              </span>
            </p>
          )}
        </div>
      </details>

      <nav className="offline-stage-nav" aria-label="Offline demo stage navigation">
        {stageNames.map(([key, name, number]) => (
          <button
            type="button"
            key={key}
            className="offline-stage-button"
            aria-current={stage === key ? "step" : undefined}
            disabled={!data || busy}
            onClick={() => goStage(key)}
          >
            <span className="offline-stage-number">{number}</span>
            <span>{name}</span>
          </button>
        ))}
      </nav>

      {busy ? (
        <div className="min-h-[60vh]">
          <Feedback state="loading">
            {t(
              "Loading the fixed synthetic fixture…",
              "स्थिर सिंथेटिक उदाहरण लोड हो रहा है…",
              "Fixed synthetic fixture load ho raha hai…",
            )}
          </Feedback>
        </div>
      ) : error || !data ? (
        <div className="panel space-y-4">
          <Feedback state="error">
            {error === "mismatch"
              ? t(
                  "The synthetic fixture failed consistency verification. No live evaluation was attempted.",
                  "सिंथेटिक उदाहरण की स्थिरता जाँच विफल रही। कोई लाइव मूल्यांकन नहीं किया गया।",
                  "Synthetic fixture consistency check fail ho gaya. Koi live evaluation attempt nahi hui.",
                )
              : t(
                  "The synthetic demo fixture service is unavailable. No live evaluation was attempted.",
                  "सिंथेटिक डेमो सेवा अभी उपलब्ध नहीं है। कोई लाइव मूल्यांकन नहीं किया गया।",
                  "Synthetic demo fixture service unavailable hai. Koi live evaluation attempt nahi hui.",
                )}
          </Feedback>
          <Button onClick={() => void load(topic, lang)}>
            {t(
              "Retry synthetic fixture",
              "सिंथेटिक उदाहरण फिर से लोड करें",
              "Synthetic fixture dobara try karein",
            )}
          </Button>
        </div>
      ) : stage === "bridgecheck" ? (
        <div className="offline-stage-content">
          <header className="offline-stage-heading">
            <p className="offline-kicker">
              {t("Stage 1 of 4 · Synthetic baseline", "चरण 1 / 4 · सिंथेटिक प्रारंभिक जाँच", "Stage 1 of 4 · Synthetic baseline")} · {data.subjectTitle}
            </p>
            <h1 ref={stageHeadingRef} tabIndex={-1}>BridgeCheck</h1>
            <p>
              {t(
                `Fixed ${data.subjectTitle} example and synthetic learner responses.`,
                `${data.subjectTitle} का स्थिर उदाहरण और सिंथेटिक उत्तर।`,
                `Fixed ${data.subjectTitle} example aur synthetic learner responses.`,
              )}
            </p>
          </header>
          <AttemptCard
            title={t("Baseline synthetic example", "प्रारंभिक सिंथेटिक उदाहरण", "Baseline synthetic example")}
            attempt={data.bridgecheck}
            source={data.source}
            language={data.language}
            term={data.term}
          />
          <Button onClick={() => goStage("intervention")}>
            {t("Continue to intervention", "सहायता पाठ देखें", "Intervention par jayein")}{" "}
            <ArrowRight size={17} />
          </Button>
        </div>
      ) : stage === "intervention" ? (
        <div className="offline-stage-content">
          <header className="offline-stage-heading">
            <p className="offline-kicker">
              {t("Stage 2 of 4 · Fixed intervention", "चरण 2 / 4 · स्थिर सहायता पाठ", "Stage 2 of 4 · Fixed intervention")} ·{" "}
              {concealedRecallSubject
                ? t("TermBridge · vocabulary recall", "TermBridge · शब्दावली अभ्यास", "TermBridge · vocabulary recall")
                : data.subjectTitle}
            </p>
            <h1 ref={stageHeadingRef} tabIndex={-1}>
              {t("Intervention", "सहायता पाठ", "Intervention")}
            </h1>
            <p>
              {t(
                "A prewritten synthetic explanation addresses the gap shown above. Its learning controls and source reference are separate.",
                "यह पूर्व-लिखित सिंथेटिक पाठ ऊपर दिखाए गए अंतर को समझाता है। इसके नियंत्रण और स्रोत संदर्भ अलग हैं।",
                "Yeh fixed synthetic lesson upar wale gap ko explain karta hai. Controls aur source reference alag hain.",
              )}
            </p>
          </header>
          <OfflineLesson
            lesson={data.lesson}
            source={data.source}
            language={data.language}
            term={data.term}
            topic={data.topic}
            intervention={data.intervention}
            revealed={termRevealed}
            onRevealChange={setTermRevealed}
          />
          <Button onClick={() => goStage("bridgeback")}>
            {t("Continue to BridgeBack", "BridgeBack पर जाएँ", "BridgeBack par jayein")}{" "}
            <ArrowRight size={17} />
          </Button>
        </div>
      ) : stage === "bridgeback" ? (
        <div className="offline-stage-content">
          <header className="offline-stage-heading">
            <p className="offline-kicker">
              {t("Stage 3 of 4 · New synthetic example", "चरण 3 / 4 · नया सिंथेटिक उदाहरण", "Stage 3 of 4 · Naya synthetic example")} · {data.subjectTitle}
            </p>
            <h1 ref={stageHeadingRef} tabIndex={-1}>BridgeBack</h1>
            <p>
              {t(
                "An independent second example with separate synthetic scores.",
                "अलग सिंथेटिक अंकों के साथ एक स्वतंत्र दूसरा उदाहरण।",
                "Alag synthetic scores ke saath independent doosra example.",
              )}
            </p>
          </header>
          <AttemptCard
            title={t("Synthetic reassessment", "सिंथेटिक पुनर्मूल्यांकन", "Synthetic reassessment")}
            attempt={data.bridgeback}
            source={data.source}
            language={data.language}
            term={data.term}
          />
          <Button onClick={() => goStage("insights")}>
            {t("View Learning Insights", "सीखने की जानकारी देखें", "Learning Insights dekhein")}{" "}
            <ArrowRight size={17} />
          </Button>
        </div>
      ) : (
        <div className="offline-stage-content">
          <header className="offline-stage-heading">
            <p className="offline-kicker">
              {t("Stage 4 of 4 · Fixed comparison", "चरण 4 / 4 · स्थिर तुलना", "Stage 4 of 4 · Fixed comparison")} · {data.subjectTitle}
            </p>
            <h1 ref={stageHeadingRef} tabIndex={-1} className="sr-only">
              {t("Learning Insights", "सीखने की जानकारी", "Learning Insights")}
            </h1>
            <p>
              {t(
                "Diagnostic summaries for these synthetic examples only.",
                "केवल इन सिंथेटिक उदाहरणों का निदान सारांश।",
                "Sirf in synthetic examples ka diagnostic summary.",
              )}
            </p>
          </header>
          <div className="offline-insights-actions">
            <Button variant="outline" onClick={() => goStage("bridgeback")}>
              <ArrowLeft size={17} />{" "}
              {t("Back to BridgeBack", "BridgeBack पर लौटें", "BridgeBack par lautein")}
            </Button>
            <Button variant="outline" onClick={resetWalkthrough}>
              <RotateCcw size={17} />{" "}
              {t("Reset walkthrough", "फिर से शुरू करें", "Walkthrough reset karein")}
            </Button>
          </div>
          <InsightsView offlineData={data.insights} offlineDemo />
        </div>
      )}
    </section>
  );
}
