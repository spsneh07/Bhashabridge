"use client";

import { topicLabel } from "../topic-label";
import * as Dialog from "@radix-ui/react-dialog";
import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { FileDown, Printer, ShieldAlert, X } from "lucide-react";
import { Button } from "../../ui";
import { languages } from "../api";
import { feedback } from "../check/feedback";
import type { Attempt, CompleteInsights, Evidence } from "./contracts";
import { insightMessages, offlineNextStepMessage, reportMessages } from "./messages";
import "./report.css";

function uniqueEvidenceFields(evidence: Evidence) {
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

function splitHighlightedPassage(quote: string, term: string) {
  const firstNewline = quote.indexOf("\n");
  const passage = firstNewline >= 0 ? quote.slice(firstNewline + 1) : quote;
  const sentences = passage.match(/[^!?।]+?(?:[!?।]|\.(?=\s|$)|$)/gu) ?? [];
  const focus = (
    sentences.find(
      (sentence) =>
        sentence.toLowerCase().includes(term.toLowerCase()) &&
        sentence.trim().length > term.length + 12,
    ) ??
    sentences[0] ??
    quote
  ).trim();
  const index = quote.indexOf(focus);
  if (index === -1 || !focus) return { before: quote, focus: "", after: "" };
  return {
    before: quote.slice(0, index),
    focus,
    after: quote.slice(index + focus.length),
  };
}

function ReportScoreBadge({
  score,
  language,
}: {
  score: 0 | 1 | 2 | null;
  language: CompleteInsights["language"];
}) {
  const { levels } = feedback(language);
  const report = reportMessages(language);
  if (score === null) {
    return (
      <span className="br-score br-score-null" data-testid="br-score-null">
        {report.notAssessed}
      </span>
    );
  }
  return (
    <span className={`br-score br-score-${score}`}>
      <strong>{score} / 2</strong> · {levels[score]}
    </span>
  );
}

function ReportEvidenceBlock({
  attempt,
  label,
  data,
  offlineDemo,
}: {
  attempt: Attempt;
  label: string;
  data: CompleteInsights;
  offlineDemo: boolean;
}) {
  const { t } = feedback(data.language);
  const messages = insightMessages(data);
  const axes = [
    [messages.conceptAxis, attempt.applicationEvidence],
    [messages.termAxis, attempt.terminologyEvidence],
  ] as const;

  return (
    <div className="br-attempt-block">
      <h4 className="br-attempt-title">{label}</h4>
      <div className="br-two-col">
        {axes.map(([axis, evidence]) => (
          <article className="br-evidence-card" key={axis}>
            <div className="br-evidence-head">
              <h5>{axis}</h5>
              {evidence ? (
                <span
                  className={`br-evidence-status br-status-${evidence.status}`}
                  data-evidence-status={evidence.status}
                >
                  {messages.evidenceStatus[evidence.status]}
                </span>
              ) : null}
            </div>
            {evidence ? (
              uniqueEvidenceFields(evidence).length ? (
                uniqueEvidenceFields(evidence).map(([field, text]) => (
                  <div className="br-quote" key={field}>
                    <span className="br-quote-label">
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
                    </span>
                    <blockquote dir="auto" lang="und">
                      {text}
                    </blockquote>
                  </div>
                ))
              ) : (
                <p className="br-muted">
                  {t(
                    offlineDemo
                      ? "No verified synthetic quotation is available for this item."
                      : "No verified learner quotation is available for this item.",
                    "इस मद के लिए सत्यापित शिक्षार्थी उद्धरण उपलब्ध नहीं है।",
                    "Is item ke liye verified learner quote available nahi hai.",
                  )}
                </p>
              )
            ) : (
              <p className="br-muted">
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
    </div>
  );
}

export function BridgeReport({
  data,
  offlineDemo = false,
}: {
  data: CompleteInsights;
  offlineDemo?: boolean;
}) {
  const { t } = feedback(data.language);
  const messages = insightMessages(data);
  const report = reportMessages(data.language);
  const skippedText = t(
    "A clarification was skipped for this check.",
    "इस जाँच में स्पष्टीकरण का उत्तर नहीं दिया गया।",
    "Is check mein clarification skip ki gayi.",
  );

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

  const sourceMeta = [
    data.sourceTitle || report.noSourceTitle,
    data.sourcePage !== null
      ? `${report.sourcePageLabel} ${data.sourcePage}`
      : null,
  ]
    .filter(Boolean)
    .join(" · ");

  const baselineOutcome = offlineDemo
    ? `Synthetic diagnostic outcome: ${data.baseline.outcome}`
    : messages.baseline;
  const reassessmentOutcome = offlineDemo
    ? `Synthetic diagnostic outcome: ${data.reassessment.outcome}`
    : messages.reassessment;

  return (
    <div
      className="bridge-report"
      lang={data.language === "hi" ? "hi" : "en"}
      data-offline-demo={offlineDemo ? "true" : "false"}
    >
      <table className="br-print-shell">
        <thead className="br-running-head">
          <tr>
            <td>
              <div className="br-head-bar">
                <div className="br-head-brand">
                  <strong>BhashaBridge</strong>
                  <span>· {report.reportTitle}</span>
                  <span className="br-head-topic">· {topicLabel(data.topic, data.language)}</span>
                </div>
                <span className="br-head-lang">{languages[data.language]}</span>
              </div>
              {offlineDemo && (
                <div className="br-synthetic-banner" role="note">
                  <strong>{report.syntheticBanner}</strong>
                  <span>{report.syntheticNote}</span>
                </div>
              )}
            </td>
          </tr>
        </thead>

        <tfoot className="br-running-foot">
          <tr>
            <td>
              <div className="br-foot-bar">
                <span>{report.footerAnonymous}</span>
                <span>{report.footerPrivacy}</span>
              </div>
            </td>
          </tr>
        </tfoot>

        <tbody>
          <tr>
            <td className="br-body-cell">
              {/* SECTION 1: Summary, Provisional Diagnosis & Separate Scores */}
              <section
                className="br-section br-page-break"
                aria-label={report.section1Title}
                data-report-section="1"
              >
                <header className="br-doc-header">
                  <p className="br-eyebrow">{report.reportSubtitle}</p>
                  <h1 className="br-title">{report.reportTitle}</h1>
                  <div className="br-meta-row">
                    <span>
                      <strong>{t("Topic", "विषय", "Topic")}:</strong> {topicLabel(data.topic, data.language)}
                    </span>
                    <span>
                      <strong>{report.sourceTitleLabel}:</strong> {sourceMeta}
                    </span>
                    <span>
                      <strong>{t("Language", "भाषा", "Language")}:</strong>{" "}
                      {languages[data.language]}
                    </span>
                  </div>
                </header>

                <div className="br-card br-privacy-strip">
                  <strong>{t("Privacy note", "गोपनीयता सूचना", "Privacy note")}:</strong>{" "}
                  {report.privacyWarning}
                </div>

                <div className="br-card">
                  <p className="br-section-kicker">{report.section1Title}</p>
                  <h2>{report.learningSummaryHeading}</h2>
                  <p className="br-summary-lead">{messages.summary}</p>
                  <p className="br-muted">
                    {offlineDemo
                      ? "These fixed responses are two synthetic examples; their difference does not establish a general learning change."
                      : messages.limitation}
                  </p>
                </div>

                <div className="br-block">
                  <h2>{report.provisionalDiagnosisHeading}</h2>
                  <div className="br-two-col">
                    <article className="br-card">
                      <h3>{messages.baselineLabel}</h3>
                      <p className="br-outcome-label" data-outcome={data.baseline.outcome}>
                        {report.outcomeLabels[data.baseline.outcome]}
                      </p>
                      <p className={offlineDemo ? "br-code-line" : undefined}>
                        {baselineOutcome}
                      </p>
                      {data.baseline.clarificationSkipped && (
                        <p className="br-inline-note">{skippedText}</p>
                      )}
                    </article>
                    <article className="br-card">
                      <h3>{messages.reassessmentLabel}</h3>
                      <p className="br-outcome-label" data-outcome={data.reassessment.outcome}>
                        {report.outcomeLabels[data.reassessment.outcome]}
                      </p>
                      <p className={offlineDemo ? "br-code-line" : undefined}>
                        {reassessmentOutcome}
                      </p>
                      {data.reassessment.clarificationSkipped && (
                        <p className="br-inline-note">{skippedText}</p>
                      )}
                    </article>
                  </div>
                  <p className="br-muted br-small-gap">
                    {report.provisionalDisclaimer}
                  </p>
                </div>

                <div className="br-block">
                  <h2>{report.separateScoresHeading}</h2>
                  <p className="br-muted br-small-gap">
                    {report.separateScoresNote}
                  </p>
                  <table className="br-score-table">
                    <thead>
                      <tr>
                        <th>{report.colDimension}</th>
                        <th>{report.colBaseline}</th>
                        <th>{report.colReassessment}</th>
                        <th>{report.colComparison}</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <td>
                          <strong>{messages.conceptAxis}</strong>
                        </td>
                        <td>
                          <ReportScoreBadge
                            score={data.baseline.concept}
                            language={data.language}
                          />
                        </td>
                        <td>
                          <ReportScoreBadge
                            score={data.reassessment.concept}
                            language={data.language}
                          />
                        </td>
                        <td>{messages.concept}</td>
                      </tr>
                      <tr>
                        <td>
                          <strong>{messages.termAxis}</strong>
                        </td>
                        <td>
                          <ReportScoreBadge
                            score={data.baseline.terminology}
                            language={data.language}
                          />
                        </td>
                        <td>
                          <ReportScoreBadge
                            score={data.reassessment.terminology}
                            language={data.language}
                          />
                        </td>
                        <td>{messages.terminology}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>

                <div className="br-card">
                  <h2>
                    {t("Reasoning to notice", "ध्यान देने योग्य तर्क", "Reasoning to notice")}
                  </h2>
                  <p>{messages.misconception}</p>
                  <div className="br-two-col br-small-gap">
                    <div className="br-subcard">
                      <h3>{messages.baselineLabel}</h3>
                      <p>{messages.misconceptionDetail(data.baseline.misconception)}</p>
                    </div>
                    <div className="br-subcard">
                      <h3>{messages.reassessmentLabel}</h3>
                      <p>
                        {messages.misconceptionDetail(data.reassessment.misconception)}
                      </p>
                    </div>
                  </div>
                  <p className="br-muted">
                    {t(
                      "This describes only the recorded examples; it is not a permanent label.",
                      "यह केवल दर्ज उदाहरणों का वर्णन है; यह स्थायी पहचान नहीं है।",
                      "Yeh sirf record kiye examples ka varnan hai; permanent label nahi.",
                    )}
                  </p>
                </div>
              </section>

              {/* SECTION 2: Diagnostic Evidence, Scoring Rationale & SourceTrace */}
              <section
                className="br-section br-page-break"
                aria-label={report.section2Title}
                data-report-section="2"
              >
                <div className="br-section-header">
                  <p className="br-section-kicker">{report.section2Title}</p>
                  <h2>{report.scoringRationaleHeading}</h2>
                </div>

                <div className="br-legend-grid">
                  {report.scoringLegend.map((item) => (
                    <div className="br-legend-item" key={item.badge}>
                      <strong>{item.badge}</strong>
                      <p>{item.text}</p>
                    </div>
                  ))}
                </div>

                <div className="br-block">
                  <h3>{report.evidenceHeading}</h3>
                  <p className="br-muted br-small-gap">{report.evidenceNote}</p>
                  <ReportEvidenceBlock
                    attempt={data.baseline}
                    label={messages.baselineLabel}
                    data={data}
                    offlineDemo={offlineDemo}
                  />
                  <ReportEvidenceBlock
                    attempt={data.reassessment}
                    label={messages.reassessmentLabel}
                    data={data}
                    offlineDemo={offlineDemo}
                  />
                </div>

                <div className="br-block br-source-section">
                  <h3>{report.sourceTraceHeading}</h3>
                  <p className="br-muted br-small-gap">
                    {report.sourceTraceNote}
                  </p>
                  {sourceQuotes.length ? (
                    sourceQuotes.map((quote, index) => {
                      const parts = splitHighlightedPassage(quote, data.topic);
                      return (
                        <article
                          className="br-source-card"
                          key={`${index}-${quote.length}`}
                        >
                          <div className="br-source-head">
                            <strong>SourceTrace</strong>
                            <span>{sourceMeta}</span>
                          </div>
                          {offlineDemo && (
                            <p className="br-muted">
                              {t(
                                "BhashaBridge-authored demonstration material · educator review pending",
                                "BhashaBridge द्वारा तैयार किया गया उदाहरण · शिक्षक समीक्षा लंबित है",
                                "BhashaBridge ka banaya demonstration material · educator review pending hai",
                              )}
                            </p>
                          )}
                          <blockquote dir="auto" lang="und">
                            {parts.before}
                            {parts.focus ? <mark>{parts.focus}</mark> : null}
                            {parts.after}
                          </blockquote>
                        </article>
                      );
                    })
                  ) : (
                    <p className="br-muted">
                      {t(
                        "No verified original source passage is available in this record.",
                        "इस रिकॉर्ड में सत्यापित मूल स्रोत अंश उपलब्ध नहीं है।",
                        "Is record mein verified original source passage available nahi hai.",
                      )}
                    </p>
                  )}
                </div>
              </section>

              {/* SECTION 3: Intervention, Reassessment, Next Steps & Limitations */}
              <section
                className="br-section"
                aria-label={report.section3Title}
                data-report-section="3"
              >
                <div className="br-section-header">
                  <p className="br-section-kicker">{report.section3Title}</p>
                  <h2>{report.interventionHeading}</h2>
                </div>

                <div className="br-card">
                  <dl className="br-kv-list">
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
                    <p className="br-inline-note">
                      {offlineDemo
                        ? "The selected synthetic support path differs from the recommendation."
                        : t(
                            "You chose a different support path from the recommendation.",
                            "आपने सुझाए गए विकल्प से अलग सहायता चुनी।",
                            "Aapne recommendation se alag support path chuna.",
                          )}
                    </p>
                  )}
                  <h4 className="br-subhead">
                    {offlineDemo
                      ? "Fixed activities shown"
                      : t("Recorded guided activities", "दर्ज निर्देशित गतिविधियाँ", "Record ki gayi guided activities")}
                  </h4>
                  {messages.completed.length ? (
                    <ul className="br-list">
                      {messages.completed.map((activity, index) => (
                        <li key={`${activity}-${index}`}>{activity}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="br-muted">
                      {t(
                        "No guided activity completion was recorded.",
                        "किसी निर्देशित गतिविधि के पूरा होने का रिकॉर्ड नहीं है।",
                        "Kisi guided activity ke complete hone ka record nahi hai.",
                      )}
                    </p>
                  )}
                  <p className="br-muted">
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
                </div>

                <div className="br-card">
                  <h2>{report.reassessmentSummaryHeading}</h2>
                  <p className="br-outcome-label" data-outcome={data.reassessment.outcome}>
                    {report.outcomeLabels[data.reassessment.outcome]}
                  </p>
                  <p className={offlineDemo ? "br-code-line" : undefined}>
                    {reassessmentOutcome}
                  </p>
                  <div className="br-two-col br-small-gap">
                    <div className="br-subcard">
                      <h3>{messages.conceptAxis}</h3>
                      <ReportScoreBadge
                        score={data.reassessment.concept}
                        language={data.language}
                      />
                    </div>
                    <div className="br-subcard">
                      <h3>{messages.termAxis}</h3>
                      <ReportScoreBadge
                        score={data.reassessment.terminology}
                        language={data.language}
                      />
                    </div>
                  </div>
                  <p className="br-muted">
                    {offlineDemo
                      ? "Fixed synthetic BridgeBack example."
                      : t(
                          "Independent BridgeBack check completed.",
                          "स्वतंत्र BridgeBack जाँच पूरी हुई।",
                          "Independent BridgeBack check complete hua.",
                        )}
                  </p>
                </div>

                <div className="br-card br-next-card">
                  <h2>{report.nextStepsHeading}</h2>
                  <p className="br-next-lead">
                    {offlineDemo
                      ? offlineNextStepMessage(data.topic, data.language)
                      : messages.suggestion}
                  </p>
                  <p className="br-muted">{report.nextStepsNote}</p>
                </div>

                <div className="br-card br-limits-card">
                  <h2>{report.limitationsHeading}</h2>
                  <ul className="br-list">
                    {report.limitationsList.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                    {offlineDemo && (
                      <li>{report.syntheticNote}</li>
                    )}
                  </ul>
                </div>
              </section>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}

export function BridgeReportButton({
  data,
  offlineDemo = false,
}: {
  data: CompleteInsights;
  offlineDemo?: boolean;
}) {
  const report = reportMessages(data.language);
  const [open, setOpen] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const [mountedForPrint, setMountedForPrint] = useState(false);
  const [printError, setPrintError] = useState("");
  const activeRef = useRef(true);

  const cleanupPrint = useCallback(() => {
    document.body.classList.remove("bridge-report-printing");
    setMountedForPrint(false);
    setPreparing(false);
  }, []);

  useEffect(() => {
    activeRef.current = true;
    const onAfterPrint = () => {
      cleanupPrint();
    };
    window.addEventListener("afterprint", onAfterPrint);
    return () => {
      activeRef.current = false;
      window.removeEventListener("afterprint", onAfterPrint);
      document.body.classList.remove("bridge-report-printing");
    };
  }, [cleanupPrint]);

  const handleConfirmPrint = useCallback(async () => {
    setPrintError("");
    setPreparing(true);
    setMountedForPrint(true);
    document.body.classList.add("bridge-report-printing");
    setOpen(false);
    try {
      if (document.fonts?.ready) {
        await document.fonts.ready;
      }
      await new Promise<void>((resolve) => {
        window.requestAnimationFrame(() => window.requestAnimationFrame(() => resolve()));
      });
      if (!activeRef.current) return;
      if (typeof window.print !== "function") {
        throw new Error("print_unavailable");
      }
      window.print();
    } catch {
      cleanupPrint();
      setOpen(true);
      setPrintError(report.printError);
    }
  }, [cleanupPrint, report.printError]);

  return (
    <>
      <Dialog.Root
        open={open}
        onOpenChange={(nextOpen) => {
          setOpen(nextOpen);
          if (!nextOpen) setPrintError("");
        }}
      >
        <Dialog.Trigger asChild>
          <Button variant="outline" type="button" disabled={preparing}>
            <FileDown size={17} aria-hidden="true" />
            {preparing ? report.preparingPrint : report.exportButton}
          </Button>
        </Dialog.Trigger>
        <Dialog.Portal>
          <Dialog.Overlay className="br-dialog-overlay" />
          <Dialog.Content
            className="panel br-dialog-content"
            lang={data.language === "hi" ? "hi" : "en"}
          >
            <Dialog.Title className="br-dialog-title">
              {report.dialogTitle}
            </Dialog.Title>
            <Dialog.Description className="br-dialog-desc">
              {report.privacyWarning}
            </Dialog.Description>
            {offlineDemo && (
              <p className="br-dialog-synthetic" role="note">
                <ShieldAlert size={17} aria-hidden="true" />
                <span>{report.syntheticBanner}</span>
              </p>
            )}
            <div className="br-dialog-instructions">
              <h3>
                <Printer size={16} aria-hidden="true" />
                {report.saveInstructionsTitle}
              </h3>
              <p>{report.saveInstructions}</p>
            </div>
            {printError && (
              <p className="br-dialog-error" role="alert">
                {printError}
              </p>
            )}
            <div className="br-dialog-actions">
              <Button
                type="button"
                disabled={preparing}
                onClick={() => void handleConfirmPrint()}
              >
                <FileDown size={17} aria-hidden="true" />
                {preparing ? report.preparingPrint : report.confirmPrint}
              </Button>
              <Dialog.Close asChild>
                <Button variant="outline" type="button">
                  {report.cancel}
                </Button>
              </Dialog.Close>
            </div>
            <Dialog.Close
              aria-label={report.cancel}
              className="br-dialog-close"
              type="button"
            >
              <X size={18} aria-hidden="true" />
            </Dialog.Close>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
      {mountedForPrint && typeof document !== "undefined"
        ? createPortal(
            <div className="bridge-report-root" aria-hidden="true">
              <BridgeReport data={data} offlineDemo={offlineDemo} />
            </div>,
            document.body,
          )
        : null}
    </>
  );
}
