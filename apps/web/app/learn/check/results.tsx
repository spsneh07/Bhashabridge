import { topicLabel } from "../topic-label";
import { useRef, useEffect, useState } from "react";
import {
  BookOpen,
  Lightbulb,
  Languages,
  LibraryBig,
  CheckCircle2,
  Compass,
  ArrowRight,
  ChevronDown,
} from "lucide-react";
import { Button } from "../../ui";
import { languages, type Language } from "../api";
import type { Snapshot, Diagnosis, Format, Choice } from "./contracts";
import { feedback } from "./feedback";
import { request } from "./request";
import "./results.css";

export function SourceTrace({
  context,
  english,
  source,
  provenance,
  page,
  title,
  language,
}: {
  context?: string;
  english?: boolean;
  source: Diagnosis["source"];
  provenance?: "bhashabridge_demo" | "learner_document";
  page?: number;
  title?: string;
  language: Language;
}) {
  const { t } = feedback(language);
  const [expanded, expand] = useState(false);
  const [traceOpen, setTraceOpen] = useState(false);
  if (!source?.quote)
    return (
      <p>
        {t(
          "No source excerpt available.",
          "स्रोत अंश उपलब्ध नहीं है।",
          "Source excerpt available nahi hai.",
        )}
      </p>
    );
  const full = context?.includes(source.quote) ? context : source.quote;
  // Pick an exact sentence, retaining original punctuation and line breaks.
  const passage =
    english && !context
      ? source.quote.slice(source.quote.indexOf("\n") + 1)
      : source.quote;
  const sentences = passage.match(/[^!?।]+?(?:[!?।]|\.(?=\s|$)|$)/gu) ?? [];
  const focus = (
    sentences.find(
      (x) =>
        x.toLowerCase().includes(source.term.toLowerCase()) &&
        x.trim().length > source.term.length + 12,
    ) ??
    sentences[0] ??
    source.quote
  ).trim();
  const compact = !context && full.length > 320 && !expanded;
  const visible = expanded ? full : compact ? focus : source.quote;
  const index = visible.indexOf(focus);
  return (
    <details
      className="trace panel"
      onToggle={(event) => setTraceOpen(event.currentTarget.open)}
    >
      <summary aria-expanded={traceOpen}>
        <LibraryBig size={21} />
        <strong>SourceTrace</strong>
        {(source.title || title || page !== undefined) && (
          <span>
            {source.title || title}
            {(source.title || title) && page !== undefined && " · "}
            {page !== undefined && `${t("Page", "पृष्ठ", "Page")} ${page}`}
          </span>
        )}
        <ChevronDown size={18} />
      </summary>
      <small>
        {english
          ? t(
              "Original English source",
              "मूल अंग्रेज़ी स्रोत",
              "Original English source",
            )
          : t(
              "Original source text",
              "स्रोत का मूल पाठ",
              "Source ka original text",
            )}
      </small>
      {provenance && (
        <small>
          {provenance === "bhashabridge_demo"
            ? t(
                "BhashaBridge-authored demonstration material · educator review pending",
                "BhashaBridge द्वारा तैयार किया गया उदाहरण · शिक्षक समीक्षा लंबित है",
                "BhashaBridge ka banaya demonstration material · educator review pending hai",
              )
            : t(
                "Source material provided by the learner",
                "स्रोत सामग्री शिक्षार्थी ने दी है",
                "Source material learner ne diya hai",
              )}
        </small>
      )}
      <blockquote dir="auto" lang={english ? "en" : undefined}>
        {visible.slice(0, index)}
        <mark>{focus}</mark>
        {visible.slice(index + focus.length)}
      </blockquote>
      {(full !== source.quote || (!context && full.length > 320)) && (
        <button
          className="underline"
          aria-expanded={expanded}
          onClick={() => expand(!expanded)}
        >
          {expanded
            ? t("Show excerpt", "अंश दिखाएँ", "Excerpt dekhein")
            : t("Read full passage", "पूरा अंश पढ़ें", "Poora passage padhein")}
        </button>
      )}
      <small>
        {t(
          "The quotation matches the material. Its accuracy needs separate review.",
          "उद्धरण सामग्री से मेल खाता है। तथ्यों की जाँच अलग से करनी होगी।",
          "Quote material se match karta hai. Facts ki alag se jaanch zaroori hai.",
        )}
      </small>
    </details>
  );
}

function Dimension({
  d,
  axis,
  language,
}: {
  d: Diagnosis;
  axis: "application" | "terminology";
  language: Language;
}) {
  const { t, levels } = feedback(language),
    idea = axis === "application",
    score = idea ? d.concept : d.terminology;
  const Icon = idea ? Lightbulb : Languages;
  const excerpt = idea ? d.reasoning : d.evidence.terminology;
  const original = d.responses[axis];
  return (
    <article className="panel">
      <h2>
        <Icon />
        {idea
          ? t("Conceptual understanding", "अवधारणा की समझ", "Concept ki samajh")
          : t(
              "English terminology recognition",
              "अंग्रेज़ी शब्द की पहचान",
              "English term ki pehchaan",
            )}
      </h2>
      <div className={"level level-" + score}>
        {score === 2 && <CheckCircle2 size={17} />}
        {levels[score ?? 3]}
      </div>
      {idea && score === 1 && (
        <p>
          {t(
            "The prediction fits, but the reasoning isn’t clear enough yet.",
            "अनुमान सही है, पर तर्क अभी स्पष्ट नहीं है।",
            "Prediction sahi hai par reasoning abhi clear nahi hai.",
          )}
        </p>
      )}
      {idea && score === 0 && d.misconception && (
        <p>
          {t(
            "Possible misunderstanding",
            "संभावित गलतफ़हमी",
            "Possible misunderstanding",
          )}{" "}
          · {d.misconception}
        </p>
      )}
      <small>{t("Your response", "आपका उत्तर", "Aapka answer")}</small>
      <blockquote dir="auto">
        {original ||
          t(
            "No response recorded.",
            "उत्तर दर्ज नहीं है।",
            "Answer record nahi hua.",
          )}
      </blockquote>
      {d.responses.axis === axis && d.responses.clarification && (
        <>
          <small>
            {t("Your clarification", "आपका स्पष्टीकरण", "Aapka clarification")}
          </small>
          <blockquote dir="auto">{d.responses.clarification}</blockquote>
        </>
      )}
      {excerpt && excerpt !== original ? (
        <>
          <small>
            {idea
              ? t("Reasoning excerpt", "तर्क का अंश", "Reasoning ka hissa")
              : t("Selected term", "चुना हुआ शब्द", "Chuna hua term")}
          </small>
          <blockquote dir="auto">{excerpt}</blockquote>
        </>
      ) : (
        !excerpt && (
          <p>
            {idea
              ? t(
                  "No separate reasoning excerpt available.",
                  "तर्क का अलग अंश उपलब्ध नहीं है।",
                  "Alag reasoning excerpt nahi mila.",
                )
              : t(
                  "No term excerpt available.",
                  "शब्द का अंश उपलब्ध नहीं है।",
                  "Term excerpt nahi mila.",
                )}
          </p>
        )
      )}
    </article>
  );
}

function Support({ d, session }: { d: Diagnosis; session: Snapshot }) {
  const { paths, formats, t } = feedback(session.language);
  const r = d.recommendation;
  const [choice, pick] = useState<Choice>(d.selected ?? r.recommended);
  const [mode, preview] = useState<Format | null>(d.format);
  const [saved, record] = useState(d.selected ? d : null);
  const [pending, wait] = useState(false);
  const [failed, fail] = useState(false);
  const lock = useRef(false);
  const persona = choice === "concept" || choice === "both";
  const matches =
    saved?.selected === choice && (!persona || saved.format === mode);
  async function save() {
    if (lock.current || matches || (persona && !mode)) return;
    lock.current = true;
    wait(true);
    try {
      const next = await request({
        action: "select",
        id: session.id,
        selection: { choice, format: persona && mode ? mode : undefined },
      });
      if (next.id !== session.id || !next.diagnosis) throw Error();
      record(next.diagnosis);
    } catch {
      try {
        const current = await request();
        if (
          current.id !== session.id ||
          !current.diagnosis ||
          current.diagnosis.readOnly
        ) {
          window.location.reload();
          return;
        }
        record(current.diagnosis);
        fail(
          current.diagnosis.selected !== choice ||
            (persona && current.diagnosis.format !== mode),
        );
      } catch {
        window.location.reload();
      }
    } finally {
      wait(false);
      lock.current = false;
    }
  }
  if (d.readOnly || !r.available)
    return (
      <div className="panel">
        {d.readOnly
          ? t(
              "Reassessment complete. Your choices are locked.",
              "पुनर्मूल्यांकन पूरा हुआ। विकल्प अब तय हैं।",
              "Reassessment complete hai. Choices locked hain.",
            )
          : t(
              "Guided lessons are available only for the two demo topics. You can still review your evidence above.",
              "निर्देशित पाठ केवल दो डेमो विषयों के लिए हैं। ऊपर अपने उत्तर देख सकते हैं।",
              "Guided lessons sirf dono demo topics ke liye hain. Aap apne answers upar dekh sakte hain.",
            )}
      </div>
    );
  return (
    <section className="panel support" id="support">
      <h2>
        <Compass />
        {t("Choose your next step", "अगला कदम चुनें", "Agla step chunein")}
      </h2>
      <p className="rationale">
        {
          {
            UNDERSTANDING_DEMONSTRATED: t(
              "Both responses fit. Try an extension to see if the relationship holds when a condition changes.",
              "दोनों उत्तर मेल खाते हैं। विस्तार अभ्यास में एक शर्त बदलकर यही संबंध जाँचें।",
              "Dono answers fit hain. Extension mein ek condition badal kar relationship check karein.",
            ),
            LIKELY_LANGUAGE_GAP: t(
              "Your explanation fits. TermBridge uses that example to practise the English name separately.",
              "आपका तर्क सही है। TermBridge उसी उदाहरण से अंग्रेज़ी नाम का अलग अभ्यास कराता है।",
              "Logic sahi hai. TermBridge usi example se English naam ki practice karata hai.",
            ),
            POSSIBLE_CONCEPT_GAP: t(
              "PersonaClass traces the reasoning behind the prediction so you can compare it with your explanation above.",
              "PersonaClass में अनुमान का आधार देखें और ऊपर दिए अपने तर्क से तुलना करें।",
              "PersonaClass mein prediction ka logic dekhein aur apne answer se compare karein.",
            ),
            POSSIBLE_MIXED_GAP: t(
              "First work through the relationship in PersonaClass. Then use TermBridge to recall its English name.",
              "पहले PersonaClass में संबंध समझें। फिर TermBridge में अंग्रेज़ी नाम याद करें।",
              "Pehle PersonaClass mein relationship samjhein. Phir TermBridge mein English naam yaad karein.",
            ),
            INCONCLUSIVE: t(
              "The evidence does not point to one clear path. Start with whichever response you want to revisit.",
              "किसी एक रास्ते के लिए पर्याप्त प्रमाण नहीं हैं। जिस उत्तर पर फिर विचार करना चाहें वहीं से शुरू करें।",
              "Ek clear path ke liye evidence kaafi nahi hai. Jis answer ko revise karna chahein usse shuru karein.",
            ),
          }[d.outcome]
        }
      </p>
      <fieldset disabled={pending || failed}>
        <legend>
          {t(
            "Our suggestion is optional. You can change your choice.",
            "सुझाव मानना ज़रूरी नहीं है। आप अपना विकल्प बदल सकते हैं।",
            "Suggestion optional hai. Aap choice badal sakte hain.",
          )}
        </legend>
        <div className="paths">
          {[r.recommended, ...r.choices.filter((c) => c !== r.recommended)].map(
            (c) => (
              <label key={c}>
                <input
                  type="radio"
                  name="path"
                  checked={c === choice}
                  onChange={() => pick(c)}
                />
                <span>
                  {c === r.recommended && (
                    <em>{t("Suggested", "सुझाव", "Suggestion")}</em>
                  )}
                  <strong>{paths[c][0]}</strong>
                  <small>{paths[c][1]}</small>
                </span>
              </label>
            ),
          )}
        </div>
        {persona && (
          <fieldset>
            <legend>
              {t(
                "Choose a PersonaClass format",
                "PersonaClass का तरीका चुनें",
                "PersonaClass format chunein",
              )}
            </legend>
            <div className="paths modes">
              {r.formats.map((m) => (
                <label key={m}>
                  <input
                    type="radio"
                    name="mode"
                    checked={mode === m}
                    onChange={() => preview(m)}
                  />
                  <span>
                    <strong>{formats[m][0]}</strong>
                    <small>{formats[m][1]}</small>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
        )}
        <div className="actions">
          <Button
            disabled={matches || pending || (persona && !mode)}
            onClick={save}
          >
            {pending
              ? t("Saving…", "सहेज रहे हैं…", "Save ho raha hai…")
              : t("Save my choice", "विकल्प सहेजें", "Choice save karein")}
            <ArrowRight size={17} />
          </Button>
          {matches && (
            <Button asChild>
              <a href="/learn/lesson">
                {t("Open workspace", "पाठ खोलें", "Lesson kholein")}
                <ArrowRight size={17} />
              </a>
            </Button>
          )}
          <div role="status">
            {matches && (
              <strong>
                {t(
                  "Saved for your next lesson",
                  "अगले पाठ के लिए सहेजा गया",
                  "Agli lesson ke liye saved",
                )}{" "}
                · {paths[choice][0]} {persona && mode && formats[mode][0]}
              </strong>
            )}
          </div>
        </div>
      </fieldset>
      {failed && (
        <p role="alert">
          {t(
            "Couldn’t confirm your choice.",
            "विकल्प की पुष्टि नहीं हुई।",
            "Choice confirm nahi hui.",
          )}{" "}
          <button
            className="underline"
            onClick={() => window.location.reload()}
          >
            {t(
              "Reload saved progress",
              "सहेजी प्रगति देखें",
              "Saved progress dekhein",
            )}
          </button>
        </p>
      )}
    </section>
  );
}

export function Results({
  session,
  diagnosis: d,
}: {
  session: Snapshot;
  diagnosis: Diagnosis;
}) {
  const { t, outcomes } = feedback(session.language);
  const title = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    title.current?.focus();
  }, []);
  return (
    <section
      className="wrap focusMode results"
      lang={session.language === "hi" ? "hi" : "en"}
    >
      <div className="flex justify-between items-center">
        <div className="eyebrow">
          <BookOpen size={18} /> BridgeCheck
        </div>
        <b>{languages[session.language]}</b>
      </div>
      <div className="finding">
        <strong>
          {t("Provisional finding", "प्रारंभिक निष्कर्ष", "Shuruaati nateeja")}
        </strong>{" "}
        · {session.title} {d.source?.term && <> / {topicLabel(d.source.term, session.language)}</>}
        <h1 ref={title} tabIndex={-1}>
          {outcomes[d.outcome]}
        </h1>
        <p>
          {t(
            "This AI-assisted interpretation is provisional and applies only to this example.",
            "एआई की मदद से निकाला गया यह शुरुआती निष्कर्ष केवल इस उदाहरण पर लागू है।",
            "AI ki madad se mila yeh initial feedback sirf is example ke liye hai.",
          )}
        </p>
      </div>
      <div className="dimensions">
        {(["application", "terminology"] as const).map((axis) => (
          <Dimension key={axis} d={d} axis={axis} language={session.language} />
        ))}
      </div>
      <SourceTrace
        english={d.recommendation.available}
        source={d.source}
        provenance={d.source?.provenance}
        title={session.title}
        page={session.page}
        language={session.language}
      />
      <Support d={d} session={session} />
      <a className="underline justify-self-center" href="/learn">
        {t("Set up a new check", "नया आकलन शुरू करें", "Naya check shuru karein")}
      </a>
    </section>
  );
}
