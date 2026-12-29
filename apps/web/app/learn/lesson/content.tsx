import { topicLabel } from "../topic-label";
import { useEffect, useRef, useState } from "react";
import katex from "katex";
import "katex/dist/katex.min.css";
import { ArrowLeft, ArrowRight, BookOpen, Eye, RotateCcw } from "lucide-react";
import { SourceTrace } from "../check/results";
import { feedback } from "../check/feedback";
import type { Lesson, Ref, Support } from "./contracts";
import { DerivativeSimulation, OsmosisSimulation } from "./simulations";

const formulas = new Set([
  String.raw`x(t)=t^2,\quad \frac{dx}{dt}=2t`,
  String.raw`v(3)=2(3)=+6\,\mathrm{m/s}`,
]);
function Equation({ math }: { math: string }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (box.current && formulas.has(math))
      katex.render(math, box.current, {
        displayMode: true,
        trust: false,
        strict: "error",
        maxExpand: 50,
        maxSize: 8,
        throwOnError: false,
      });
  }, [math]);
  return <div className="formula" ref={box} />;
}
export type FormatProgress = {
  step: number;
  showAll: boolean;
  diagramLabel: number;
};

function Diagram({
  lesson,
  w,
  initialLabel = 0,
  onLabelChange,
}: {
  lesson: Lesson;
  w: Support;
  initialLabel?: number;
  onLabelChange?: (index: number) => void;
}) {
  const [step, chooseRaw] = useState(initialLabel);
  const [zoom, enlarge] = useState(false);
  const choose = (next: number | ((prev: number) => number)) => {
    const value = typeof next === "function" ? next(step) : next;
    chooseRaw(value);
    onLabelChange?.(value);
  };
  const { t } = feedback(w.language);
  const v = lesson.visual!;
  const facts = lesson.blocks.filter((b) => b.kind !== "illustration");
  const safeStep = Math.min(step, Math.max(0, facts.length - 1));
  return (
    <figure>
      <div
        className={
          w.term === "derivative" ? "diagram diagram--math" : "diagram"
        }
        role={w.term === "derivative" ? "region" : undefined}
        aria-label={
          w.term === "derivative"
            ? t(
                "Scrollable mathematics graph",
                "स्क्रॉल किया जा सकने वाला गणितीय ग्राफ़",
                "Scroll karne wala mathematics graph",
              )
            : undefined
        }
        tabIndex={zoom || w.term === "derivative" ? 0 : undefined}
      >
        {/* Image context isolates the server's fixed SVG template from the document. */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={"data:image/svg+xml;charset=utf-8," + encodeURIComponent(v.svg)}
          style={
            zoom ? { width: "max(600px, 140%)", maxWidth: "none" } : undefined
          }
          alt={v.alt}
        />
      </div>
      <figcaption>
        {w.term === "derivative" && (
          <span className="graph-help">
            {t("Swipe or use ← → to see both axes.", "दोनों अक्ष देखने के लिए स्वाइप करें या ← → दबाएँ।", "Dono axes ke liye swipe karein ya ← → dabayein.")}
          </span>
        )}
        {t(
          "Explore the labels below",
          "नीचे दिए संकेत देखें",
          "Neeche labels explore karein",
        )}
        {" · "}
        <button aria-pressed={zoom} onClick={() => enlarge(!zoom)}>
          {zoom
            ? t("Fit diagram", "पूरा चित्र", "Fit diagram")
            : t("Enlarge", "बड़ा करें", "Zoom karein")}
        </button>
      </figcaption>
      <div
        className="explore"
        role="group"
        aria-label={t("Diagram labels", "चित्र के लेबल", "Diagram labels")}
        onKeyDown={(e) => {
          if (e.key === "ArrowRight") {
            e.preventDefault();
            choose((s) => (s + 1) % facts.length);
          } else if (e.key === "ArrowLeft") {
            e.preventDefault();
            choose((s) => (s - 1 + facts.length) % facts.length);
          }
        }}
      >
        {facts.map((b, i) => (
          <button key={i} type="button" aria-pressed={safeStep === i} onClick={() => choose(i)}>
            {lesson.labels?.[i] ?? b.text.split(" ").slice(0, 4).join(" ")}
          </button>
        ))}
      </div>
      <div aria-live="polite" className="insight diagramInsight">
        <div className="diagramInsightHead">
          <span className="stepCounter">
            {t(`Label ${safeStep + 1} of ${facts.length}`, `संकेत ${safeStep + 1} / ${facts.length}`, `Label ${safeStep + 1} / ${facts.length}`)}
          </span>
          {facts.length > 1 && (
            <div className="diagramNav">
              <button
                type="button"
                disabled={safeStep === 0}
                aria-label={t("Previous label", "पिछला लेबल", "Pichhla label")}
                onClick={() => choose((s) => Math.max(0, s - 1))}
              >
                <ArrowLeft size={14} aria-hidden="true" />
                {t("Prev", "पिछला", "Prev")}
              </button>
              <button
                type="button"
                disabled={safeStep >= facts.length - 1}
                aria-label={t("Next label", "अगला लेबल", "Agla label")}
                onClick={() => choose((s) => Math.min(facts.length - 1, s + 1))}
              >
                {t("Next", "अगला", "Next")}
                <ArrowRight size={14} aria-hidden="true" />
              </button>
            </div>
          )}
        </div>
        <p>{facts[safeStep].text}</p>
        {facts[safeStep].math && <Equation math={facts[safeStep].math} />}
      </div>
    </figure>
  );
}

export function ProgressiveBlocks({
  blocks,
  term,
  mode,
  language,
  renderEquation,
  initialStep = 0,
  initialShowAll = false,
  onStepChange,
  onShowAllChange,
}: {
  blocks: Lesson["blocks"];
  term: string;
  mode: Lesson["mode"];
  language: Support["language"];
  renderEquation?: (math: string) => React.ReactNode;
  initialStep?: number;
  initialShowAll?: boolean;
  onStepChange?: (step: number) => void;
  onShowAllChange?: (showAll: boolean) => void;
}) {
  const { t } = feedback(language);
  const [index, setIndexRaw] = useState(initialStep);
  const [showAll, setShowAllRaw] = useState(initialShowAll);
  const setIndex = (next: number | ((prev: number) => number)) => {
    const value = typeof next === "function" ? next(index) : next;
    setIndexRaw(value);
    onStepChange?.(value);
  };
  const setShowAll = (next: boolean | ((prev: boolean) => boolean)) => {
    const value = typeof next === "function" ? next(showAll) : next;
    setShowAllRaw(value);
    onShowAllChange?.(value);
  };
  const total = blocks.length;
  const visible = showAll ? blocks : [blocks[Math.min(index, total - 1)]];

  if (total <= 1) {
    return (
      <div className={mode === "steps" ? "numbered" : ""}>
        {blocks.map((b, i) => (
          <section className={b.kind} key={i}>
            <p>
              {b.text.split(term).map((part, j) => (
                <span key={j}>
                  {j > 0 && <mark>{term}</mark>}
                  {part}
                </span>
              ))}
            </p>
            {b.math && renderEquation?.(b.math)}
          </section>
        ))}
      </div>
    );
  }

  return (
    <div
      className="stepDeck"
      aria-label={
        mode === "story"
          ? t("Guided story steps", "क्रमिक कहानी चरण", "Guided story steps")
          : t("Guided reasoning steps", "क्रमिक तर्क चरण", "Guided reasoning steps")
      }
      onKeyDown={(e) => {
        if (showAll) return;
        if (e.key === "ArrowRight" && index < total - 1) {
          e.preventDefault();
          setIndex((i) => i + 1);
        } else if (e.key === "ArrowLeft" && index > 0) {
          e.preventDefault();
          setIndex((i) => i - 1);
        }
      }}
    >
      <div className="stepDeckHeader">
        <span className="stepCounter">
          {showAll
            ? t(`All ${total} steps`, `सभी ${total} चरण`, `Sabhi ${total} steps`)
            : t(`Step ${index + 1} of ${total}`, `चरण ${index + 1} / ${total}`, `Step ${index + 1} / ${total}`)}
        </span>
        <button
          type="button"
          className="stepToggleBtn"
          aria-pressed={showAll}
          onClick={() => setShowAll((v) => !v)}
        >
          <Eye size={14} aria-hidden="true" />
          {showAll
            ? t("Step-by-step", "एक-एक चरण", "Step-by-step")
            : t("Show all", "सभी दिखाएँ", "Sab dikhayein")}
        </button>
      </div>
      {!showAll && (
        <div className="stepProgress" aria-hidden="true">
          <span style={{ width: `${((index + 1) / total) * 100}%` }} />
        </div>
      )}
      <div className={mode === "steps" ? "numbered stepDeckBody" : "stepDeckBody"} aria-live="polite">
        {visible.map((b, i) => {
          const actualIndex = showAll ? i : index;
          return (
            <section className={b.kind} key={actualIndex}>
              {b.kind === "illustration" ? (
                <strong>
                  {t("Illustrative scene", "काल्पनिक दृश्य", "Example scene")}
                </strong>
              ) : mode === "story" && actualIndex === 1 ? (
                <strong>
                  {t("How the science works", "वैज्ञानिक संबंध", "Science se connection")}
                </strong>
              ) : null}
              <p>
                {b.text.split(term).map((part, j) => (
                  <span key={j}>
                    {j > 0 && <mark>{term}</mark>}
                    {part}
                  </span>
                ))}
              </p>
              {b.math && renderEquation?.(b.math)}
            </section>
          );
        })}
      </div>
      {!showAll && (
        <div className="stepDeckControls">
          <button
            type="button"
            disabled={index === 0}
            onClick={() => setIndex((i) => Math.max(0, i - 1))}
          >
            <ArrowLeft size={15} aria-hidden="true" />
            {t("Previous", "पिछला", "Pichhla")}
          </button>
          {index < total - 1 ? (
            <button
              type="button"
              className="stepPrimaryBtn"
              onClick={() => setIndex((i) => Math.min(total - 1, i + 1))}
            >
              {t("Next step", "अगला चरण", "Agla step")}
              <ArrowRight size={15} aria-hidden="true" />
            </button>
          ) : (
            <button type="button" onClick={() => setIndex(0)}>
              <RotateCcw size={15} aria-hidden="true" />
              {t("Replay", "दोबारा देखें", "Replay")}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
export function Content({
  w,
  lesson: l,
  title,
  page,
  progress,
  onProgressChange,
}: {
  w: Support;
  lesson: Lesson;
  title: string;
  page: number;
  progress?: FormatProgress;
  onProgressChange?: (next: Partial<FormatProgress>) => void;
}) {
  const { t } = feedback(w.language);
  const [practice, setPractice] = useState<"teach" | "recall" | "review">(
    "teach",
  );
  const cover = practice === "recall";
  const [draft, write] = useState("");
  const [ref, select] = useState<Ref | null>(null);
  const response = draft
    .trim()
    .toLowerCase()
    .replace(/[.।]+$/, "");
  const matches =
    response === w.term.toLowerCase() ||
    (w.term === "derivative" && response === "first derivative") ||
    ((w.term === "ohms_law" || w.term.toLowerCase() === "ohm's law") &&
      (response === "ohm's law" || response === "ohms law")) ||
    ((w.term === "limiting_reactant" ||
      w.term.toLowerCase() === "limiting reactant") &&
      (response === "limiting reactant" || response === "limiting reagent"));
  const contrast =
    l.contrasts && Object.hasOwn(l.contrasts, response)
      ? l.contrasts[response]
      : null;
  const labels = {
    rule: t("Definition", "परिभाषा", "Definition"),
    example: t("Worked example", "हल किया उदाहरण", "Example"),
    terms: t("Related terms", "संबंधित शब्द", "Related terms"),
  };
  const refs = Array.from(
    new Set([
      ...l.blocks.flatMap((b) => b.refs),
      ...(l.refs ?? []),
      ...(l.visual?.refs ?? []),
    ]),
  );
  const englishTerm = w.term.includes("_") ? topicLabel(w.term, "en") : w.term;
  const term = l.mode === "term_only",
    extension = l.mode === "extension";
  function links(keys: Ref[]) {
    return (
      <span className="refs">
        {keys.map((k) => (
          <button
            key={k}
            aria-pressed={selected === k}
            onClick={() => {
              select(k);
              requestAnimationFrame(() => {
                const panel =
                  document.querySelector<HTMLDetailsElement>(
                    "#citations details",
                  );
                if (panel) {
                  panel.open = true;
                  panel.querySelector("summary")?.focus();
                  panel.scrollIntoView({ block: "center" });
                }
              });
            }}
          >
            <BookOpen size={13} />
            {labels[k]}
          </button>
        ))}
      </span>
    );
  }
  const selected = ref ?? refs[0];
  const summary = l.blocks.filter((b) => b.kind === "worked").at(-1);
  return (
    <>
      {!cover && (
        <>
          {term && <h1>{englishTerm}</h1>}
          {!extension && (
            <details className="original" open={term || !!l.focus_prompt}>
              <summary>
                {t(
                  "Your original explanation",
                  "आपका मूल उत्तर",
                  "Aapka original answer",
                )}
              </summary>
              <blockquote dir="auto">{w.original}</blockquote>
              {w.clarification && (
                <>
                  <small>
                    {t(
                      "Your clarification",
                      "आपका स्पष्टीकरण",
                      "Aapka clarification",
                    )}
                  </small>
                  <blockquote dir="auto">{w.clarification}</blockquote>
                </>
              )}
              {term && (
                <small>
                  {t(
                    "Your English response",
                    "अंग्रेज़ी में आपका उत्तर",
                    "Aapka English answer",
                  )}{" "}
                  · {w.terminology}
                </small>
              )}
            </details>
          )}
          {l.acknowledgement && <p className="insight">{l.acknowledgement}</p>}
          {l.focus_prompt && <p className="insight">{l.focus_prompt}</p>}
          {l.visual ? (
            <>
              <Diagram
                lesson={l}
                w={w}
                initialLabel={progress?.diagramLabel ?? 0}
                onLabelChange={(diagramLabel) => onProgressChange?.({ diagramLabel })}
              />
              {w.term === "osmosis" && <OsmosisSimulation language={w.language} />}
              {w.term === "derivative" && <DerivativeSimulation language={w.language} />}
            </>
          ) : (
            <ProgressiveBlocks
              blocks={l.blocks}
              term={w.term}
              mode={l.mode}
              language={w.language}
              initialStep={progress?.step ?? 0}
              initialShowAll={progress?.showAll ?? false}
              onStepChange={(step) => onProgressChange?.({ step })}
              onShowAllChange={(showAll) => onProgressChange?.({ showAll })}
              renderEquation={(math) => <Equation math={math} />}
            />
          )}
          {l.example && <p className="worked">{l.example}</p>}
          {l.mode === "steps" && summary && (
            <div className="insight">
              <strong>{t("Takeaway", "सार", "Yaad rakhein")}</strong> ·{" "}
              {l.takeaway ?? summary.text}
            </div>
          )}
        </>
      )}
      {l.reflection && (
        <section className="practice">
          <strong>
            {t("Try a change", "एक बदलाव सोचें", "Ek change sochiye")}
          </strong>
          <p>{l.reflection}</p>
        </section>
      )}
      {l.exercise && (
        <section className="practice">
          <strong>
            {extension
              ? t("Apply the idea", "विचार को आज़माएँ", "Idea apply karein")
              : t("Recall practice", "शब्द अभ्यास", "Recall practice")}
          </strong>
          {term ? (
            <>
              <p>
                {t(
                  "Local practice only. This response is not saved or graded. BridgeBack is separate.",
                  "यह केवल स्थानीय अभ्यास है। आपका उत्तर सहेजा या अंकित नहीं होगा। BridgeBack अलग है।",
                  "Yeh sirf local practice hai. Answer save ya grade nahi hoga. BridgeBack alag hai.",
                )}
              </p>
              {cover ? (
                <p>
                  {w.term === "osmosis"
                    ? t(
                        "Name the net movement of water across a selective membrane due to a concentration difference.",
                        "सांद्रता में अंतर से चयनात्मक झिल्ली के पार पानी के शुद्ध बहाव का अंग्रेज़ी नाम क्या है?",
                        "Concentration difference se selective membrane ke paar net water flow ka English naam kya hai?",
                      )
                    : w.term === "ohms_law" || w.term.toLowerCase() === "ohm's law"
                      ? t(
                          "Name the law stating that at constant temperature, current through an ohmic resistor is proportional to voltage.",
                          "स्थिर तापमान पर प्रतिरोधक से बहने वाली धारा को वोल्टता के समानुपाती बताने वाले नियम का अंग्रेज़ी नाम क्या है?",
                          "Constant temperature par ohmic resistor mein current ko voltage ke proportional batane wale law ka English naam kya hai?",
                        )
                      : w.term === "limiting_reactant" ||
                          w.term.toLowerCase() === "limiting reactant"
                        ? t(
                            "Name the reactant that is completely consumed first and limits product formed.",
                            "जो अभिकारक पहले पूरी तरह समाप्त होता है और उत्पाद की मात्रा सीमित करता है, उसका अंग्रेज़ी नाम क्या है?",
                            "Jo reactant pehle poori tarah khatam hota hai aur product limit karta hai, uska English naam kya hai?",
                          )
                        : t(
                            "Which English term names the instantaneous rate of change?",
                            "तात्कालिक परिवर्तन दर का अंग्रेज़ी नाम क्या है?",
                            "Instantaneous rate of change ka English naam kya hai?",
                          )}
                </p>
              ) : (
                <button
                  onClick={() => {
                    write("");
                    setPractice("recall");
                  }}
                >
                  {t("Start recall", "शब्द अभ्यास शुरू करें", "Recall shuru karein")}
                </button>
              )}
              {practice === "review" && (
                <p role="status">
                  {matches
                    ? t(
                        `Correct — ${englishTerm} is the English technical term.`,
                        `सही — ${englishTerm} अंग्रेज़ी तकनीकी शब्द है।`,
                        `Sahi — ${englishTerm} English technical term hai.`,
                      )
                    : contrast
                      ? t(
                          `That is a different term: ${contrast} The term here is ${englishTerm}.`,
                          `यह अलग शब्द है: ${contrast} यहाँ का शब्द ${englishTerm} है।`,
                          `Yeh alag term hai: ${contrast} Yahan ka term ${englishTerm} hai.`,
                        )
                      : t(
                          `That is not the term for this example. The English technical term is ${englishTerm}.`,
                          `यह इस उदाहरण का शब्द नहीं है। अंग्रेज़ी तकनीकी शब्द ${englishTerm} है।`,
                          `Yeh is example ka term nahi hai. English technical term ${englishTerm} hai.`,
                        )}
                </p>
              )}
            </>
          ) : (
            <p>{l.exercise}</p>
          )}
          {(!term || cover) && (
            <label>
              {term
                ? t(
                    "Enter the English technical term",
                    "अंग्रेज़ी तकनीकी शब्द लिखें",
                    "English technical term likhein",
                  )
                : t(
                    "Explain your reasoning",
                    "अपना तर्क समझाएँ",
                    "Apni reasoning samjhaayein",
                  )}
              {cover ? (
                <input
                  type="text"
                  autoFocus
                  autoComplete="off"
                  spellCheck={false}
                  value={draft}
                  onChange={(e) => write(e.target.value)}
                  maxLength={2000}
                />
              ) : (
                <textarea
                  rows={2}
                  value={draft}
                  onChange={(e) => write(e.target.value)}
                  maxLength={2000}
                />
              )}
            </label>
          )}
          {cover && (
            <div className="termPracticeActions">
              <button
                type="button"
                disabled={!draft.trim()}
                onClick={() => setPractice("review")}
              >
                {t(
                  "Submit and compare",
                  "उत्तर देकर तुलना करें",
                  "Submit aur compare karein",
                )}
              </button>
            </div>
          )}
          {practice === "review" && term && (
            <div className="termPracticeActions">
              <button
                type="button"
                onClick={() => {
                  write("");
                  setPractice("recall");
                }}
              >
                <RotateCcw size={14} aria-hidden="true" />
                {t("Try again", "फिर कोशिश करें", "Dobara try karein")}
              </button>
            </div>
          )}
        </section>
      )}
      {!cover && selected && (
        <div id="citations">
          {links(refs)}
          <SourceTrace
            key={selected}
            language={w.language}
            provenance={
              w.demonstration ? "bhashabridge_demo" : undefined
            }
            page={page}
            english
            context={l.context}
            title={title}
            source={{
              term: w.term,
              id: l.source_id,
              quote: l.sources[selected],
            }}
          />
        </div>
      )}
    </>
  );
}
