"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { LockKeyhole, ArrowRight, Check, BookOpen } from "lucide-react";
import { Button, Feedback, PanelSkeleton } from "../../ui";
import { languages } from "../api";
import {
  request,
  explanation,
  protectHistory,
  canRetryEvaluation,
  WorkflowFailure,
} from "./request";
import type { Snapshot, Action, Command } from "./contracts";

import { feedback } from "./feedback";
import { Results } from "./results";
const steps: Partial<
  Record<Snapshot["state"], "start" | "reveal" | "evaluate" | "continue">
> = {
  MATERIAL_READY: "start",
  APPLICATION_SUBMITTED: "reveal",
  TERMINOLOGY_SUBMITTED: "evaluate",
  DIAGNOSIS_READY: "continue",
};
export function Assessment({
  request: sendRequest = request,
  transfer = false,
}: {
  // null hands control back to the completed lesson workspace.
  request?: (command?: Command) => Promise<Snapshot | null>;
  transfer?: boolean;
}) {
  const [s, show] = useState<Snapshot>(),
    [busy, set] = useState("Restoring assessment…"),
    [error, warn] = useState(""),
    [errorRetryable, setErrorRetryable] = useState(true);
  const [text, write] = useState(""),
    [confirm, ask] = useState(false);
  const clarify = s?.state === "CLARIFICATION_PENDING";
  const context = clarify ? s.clarificationContext : undefined;
  const { t } = feedback(s?.language ?? "en");
  const lock = useRef(false),
    heading = useRef<HTMLHeadingElement>(null);
  const restoreFailure = useCallback(
    (error: unknown, language?: Snapshot["language"]) => {
      if (
        !transfer &&
        error instanceof WorkflowFailure &&
        error.status === 409 &&
        error.code === "active_bridgeback"
      ) {
        window.location.replace("/learn/lesson");
      }
      show(undefined);
      warn(explanation(error, language));
    },
    [transfer],
  );
  useEffect(() => {
    let active = true;
    function restore() {
      sendRequest()
        .then((data) => {
          if (active && data) {
            show(data);
            warn("");
          }
        })
        .catch((code) => {
          if (active) restoreFailure(code);
        })
        .finally(() => {
          if (active) set("");
        });
    }
    restore();
    const cleanup = transfer ? undefined : protectHistory();
    return () => {
      active = false;
      cleanup?.();
    };
  }, [sendRequest, restoreFailure, transfer]);
  useEffect(() => {
    heading.current?.focus();
  }, [s?.state, confirm]);
  async function send(action: Action) {
    if (!s || lock.current) return;
    lock.current = true;
    set(
      action === "evaluate"
        ? t(
            "Checking your reasoning and English term separately…",
            "आपके तर्क और अंग्रेज़ी शब्द की अलग-अलग जाँच हो रही है…",
            "Logic aur English term alag check ho rahe hain…",
          )
        : t(
            "Saving progress…",
            "प्रगति सहेजी जा रही है…",
            "Progress save ho rahi hai…",
          ),
    );
    warn("");
    setErrorRetryable(true);
    try {
      if (action === "evaluate" && error) {
        // A previous evaluation may have committed since the error was shown.
        const saved = await sendRequest().catch((cause) => restoreFailure(cause, s.language));
        if (!saved) return;
        if (saved.id !== s.id || saved.state !== "TERMINOLOGY_SUBMITTED") {
          write("");
          ask(false);
          show(saved);
          return;
        }
        if (!saved.applicationLocked || !saved.termLocked) {
          restoreFailure(new WorkflowFailure(409, "invalid_transition"), saved.language);
          return;
        }
      }
      const next = await sendRequest({
        action,
        id: s.id,
        text: action === "skip" ? undefined : text || undefined,
      });
      if (!next) return;
      show(next);
      write("");
      ask(false);
    } catch (code) {
      try {
        const saved = await sendRequest();
        if (!saved) return;
        if (saved.id !== s.id || saved.state !== s.state) {
          write("");
          ask(false);
          show(saved);
        } else {
          const evaluating = action === "evaluate" && saved.state === "TERMINOLOGY_SUBMITTED";
          setErrorRetryable(canRetryEvaluation(code));
          warn(explanation(
            code,
            saved.language,
            evaluating && saved.applicationLocked && saved.termLocked,
            evaluating ? (transfer ? "BridgeBack" : "BridgeCheck") : "other",
          ));
        }
      } catch (restoreError) {
        restoreFailure(restoreError, s.language);
      }
    } finally {
      lock.current = false;
      set("");
    }
  }
  const term = s?.state === "TERMINOLOGY_PENDING",
    short = term || context?.axis === "terminology",
    done = s?.state === "INTERVENTION_READY";
  // Discard a previously rendered result when returning to a background tab.
  useEffect(() => {
    if (!done) return;
    function refresh() {
      if (!document.hidden) window.location.reload();
    }
    document.addEventListener("visibilitychange", refresh);
    return () => document.removeEventListener("visibilitychange", refresh);
  }, [done]);
  if (done && s?.diagnosis)
    return <Results key={s.id} session={s} diagnosis={s.diagnosis} />;
  const step = s && steps[s.state];
  // Offer only choices already disclosed by this locked question.
  const structuredTerm =
    term && s.question
      ? s.question.match(/^([\s\S]+?\?)\s*A\)\s*([^?]+?)\s+B\)\s*([^?]+?)\s+C\)\s*([^?]+?)\s*$/)
      : null;
  const questionText = structuredTerm ? structuredTerm[1].trim() : s?.question;
  const parsedOptions = structuredTerm
    ? [structuredTerm[2].trim(), structuredTerm[3].trim(), structuredTerm[4].trim()]
    : null;
  const legacyOptions =
    term && !parsedOptions && s.question
      ? s.question.match(
          /\b(osmosis|evaporation|filtration|derivative|mean|integral)\b/gi,
        )
      : null;
  const rawChoices = parsedOptions ?? legacyOptions;
  const choices =
    rawChoices &&
    rawChoices.length === 3 &&
    rawChoices.every((x) => x.length > 0) &&
    new Set(rawChoices.map((x) => x.toLowerCase())).size === 3
      ? rawChoices
      : [];
  const field = {
    name: "response",
    required: true,
    maxLength: 2000,
    value: text,
    disabled: !!busy,
    readOnly: confirm,
    onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
      write(e.target.value),
    "aria-describedby": context ? "scenario question hint" : "question hint",
  };
  const action = term
    ? "terminology"
    : clarify
      ? "clarification"
      : "application";
  return (
    <section className="wrap focusMode check">
      <div className="flex items-center justify-between mb-6">
        <div className="eyebrow">
          <BookOpen size={18} /> {transfer ? "BridgeBack" : "BridgeCheck"}
        </div>
        {s && <b>{languages[s.language]}</b>}
      </div>
      {!s && busy && (
        <PanelSkeleton
          label={busy}
          rows={3}
        />
      )}
      <div className="panel" hidden={!s} aria-busy={!!busy}>
        {s && (
          <>
            <div className="flex justify-between gap-3 text-sm">
              <b>
                {clarify
                  ? t("Page", "पृष्ठ", "Page")
                  : s.title + " · " + t("Page", "पृष्ठ", "Page")}{" "}
                {s.page}
              </b>
              <span>
                {done
                  ? t("Complete", "पूरा", "Poora")
                  : clarify
                    ? t(
                        "Optional clarification",
                        "वैकल्पिक स्पष्टीकरण",
                        "Optional clarification",
                      )
                    : s.termLocked
                      ? t("Review", "समीक्षा", "Review")
                      : s.applicationLocked
                        ? t("English term", "अंग्रेज़ी शब्द", "English term")
                        : t(
                            "Application",
                            "अवधारणा का प्रयोग",
                            "Idea apply karein",
                          )}
              </span>
            </div>
            <ol
              className="stageStepper"
              aria-label={t(
                "Assessment stages",
                "आकलन के चरण",
                "Assessment stages",
              )}
            >
              {[
                {
                  key: "apply",
                  done: s.applicationLocked,
                  active: !s.applicationLocked && !clarify,
                  label: t("Apply idea", "विचार लागू करें", "Idea apply"),
                },
                {
                  key: "term",
                  done: s.termLocked,
                  active: s.applicationLocked && !s.termLocked && !clarify,
                  label: t("English term", "अंग्रेज़ी शब्द", "English term"),
                },
                {
                  key: "review",
                  done: !!done,
                  active: s.termLocked && !done,
                  label: t("Review", "समीक्षा", "Review"),
                },
              ].map((st, idx) => (
                <li
                  key={st.key}
                  aria-current={st.active ? "step" : undefined}
                  className={
                    st.done ? "is-done" : st.active ? "is-active" : undefined
                  }
                >
                  <span className="stageDot" aria-hidden="true">
                    {st.done ? <Check size={12} /> : idx + 1}
                  </span>
                  <span>{st.label}</span>
                </li>
              ))}
            </ol>
            <progress
              className="sr-only"
              aria-label={t(
                "Assessment progress",
                "आकलन की प्रगति",
                "Assessment progress",
              )}
              max={3}
              value={done ? 3 : s.termLocked ? 2 : s.applicationLocked ? 1 : 0}
            />
            <h1 ref={heading} tabIndex={-1}>
              {confirm
                ? t(
                    "Lock your response?",
                    "उत्तर पक्का करें?",
                    "Answer lock karein?",
                  )
                : done
                  ? t(
                      "Provisional finding",
                      "प्रारंभिक निष्कर्ष",
                      "Shuruaati nateeja",
                    )
                  : clarify
                    ? short
                      ? t(
                          "Clarify your English term",
                          "अंग्रेज़ी शब्द स्पष्ट करें",
                          "Apna English term batayein",
                        )
                      : t(
                          "Clarify your reasoning",
                          "अपना तर्क स्पष्ट करें",
                          "Apna reason samjhayen",
                        )
                    : term
                      ? t(
                          "Recognize the English term",
                          "अंग्रेज़ी शब्द पहचानें",
                          "English term pehchanein",
                        )
                      : s.termLocked
                        ? t(
                            "Your responses are locked",
                            "आपके उत्तर दर्ज हो गए हैं",
                            "Answers lock ho gaye",
                          )
                        : s.applicationLocked
                          ? t(
                              "Explanation locked",
                              "तर्क दर्ज हो गया है",
                              "Explanation lock ho gaya",
                            )
                          : t(
                              "Apply the idea",
                              "अवधारणा का प्रयोग करें",
                              "Idea apply karein",
                            )}
            </h1>
            {s.question && (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (text.trim() && !busy) {
                    if (confirm) void send(action);
                    else ask(true);
                  }
                }}
              >
                {context && (
                  <div
                    id="scenario"
                    className="mt-5 leading-relaxed"
                    lang={s.language === "hi" ? "hi" : "en"}
                  >
                    <strong>{t("Scenario", "स्थिति", "Situation")}</strong>
                    <p dir="auto">{context.scenario}</p>
                  </div>
                )}
                <p
                  id="question"
                  className="prompt"
                  lang={!term && s.language === "hi" ? "hi" : "en"}
                >
                  {questionText}
                </p>
                {choices.length > 0 && !confirm && (
                  <div className="termChoices">
                    {choices.map((word) => (
                      <button
                        type="button"
                        key={word}
                        disabled={!!busy}
                        aria-pressed={
                          word.toLowerCase() === text.trim().toLowerCase()
                        }
                        onClick={() => write(word.toLowerCase())}
                      >
                        {word}
                      </button>
                    ))}
                  </div>
                )}
                <label>
                  {short
                    ? t("English term", "अंग्रेज़ी शब्द", "English term")
                    : t("Your response", "आपका उत्तर", "Aapka answer")}
                  {short ? (
                    <input
                      type="text"
                      autoComplete="off"
                      spellCheck={false}
                      {...field}
                    />
                  ) : (
                    <textarea rows={5} {...field} />
                  )}
                </label>
                <div className="inputMetaRow" aria-live="polite">
                  <span>
                    {text.length} / 2000{" "}
                    {t("characters", "अक्षर", "characters")}
                  </span>
                  {text && !confirm && (
                    <span className="draftPill">
                      {t(
                        "Draft kept in this tab until refresh",
                        "रीफ़्रेश तक ड्राफ़्ट इसी टैब में रहेगा",
                        "Refresh tak draft is tab mein rahega",
                      )}
                    </span>
                  )}
                </div>
                <small id="hint">
                  {confirm
                    ? t(
                        "Once submitted, this answer cannot be edited.",
                        "जमा करने के बाद उत्तर बदला नहीं जा सकता।",
                        "Submit karne ke baad answer badal nahi sakte.",
                      )
                    : choices.length
                      ? t(
                          "Select an option or type your own English response.",
                          "विकल्प चुनें या अपना उत्तर अंग्रेज़ी में लिखें।",
                          "Option chunein ya English mein apna answer likhein.",
                        )
                      : short
                        ? t(
                            "Write your choice in English.",
                            "अपना चुना हुआ शब्द अंग्रेज़ी में लिखें।",
                            "Apna chuna hua term English mein likhein.",
                          )
                        : t(
                            "Explain in English, हिन्दी or Hinglish. Romanized Hindi is welcome.",
                            "अपना तर्क हिन्दी, अंग्रेज़ी या हिंग्लिश में लिखें। हिन्दी रोमन लिपि में भी लिख सकते हैं।",
                            "English, Hindi ya Hinglish mein samjhayen. Roman Hindi bhi chalegi.",
                          )}{" "}
                  {text &&
                    t(
                      "Unsaved draft · lost on refresh.",
                      "पेज फिर से लोड करने पर ड्राफ़्ट मिट जाएगा।",
                      "Refresh karne par draft mit jayega.",
                    )}
                </small>
                <div className="flex gap-3 flex-wrap mt-5">
                  <Button disabled={!text.trim() || !!busy}>
                    <LockKeyhole size={17} />
                    {confirm
                      ? t(
                          "Confirm and lock",
                          "पुष्टि करके जमा करें",
                          "Confirm karke lock karein",
                        )
                      : t("Review answer", "उत्तर जाँचें", "Answer check karein")}
                  </Button>
                  {confirm ? (
                    <Button
                      type="button"
                      variant="outline"
                      disabled={!!busy}
                      onClick={() => ask(false)}
                    >
                      {t("Edit answer", "उत्तर बदलें", "Answer badlein")}
                    </Button>
                  ) : (
                    clarify && (
                      <Button
                        type="button"
                        variant="outline"
                        disabled={!!busy}
                        onClick={() => send("skip")}
                      >
                        {t(
                          "Skip clarification",
                          "स्पष्टीकरण छोड़ें",
                          "Clarification skip karein",
                        )}
                      </Button>
                    )
                  )}
                </div>
              </form>
            )}
            {s.applicationLocked && (
              <div className="my-5 flex items-center gap-2">
                <Check size={18} />
                <small>
                  {t(
                    "Explanation saved",
                    "तर्क सहेजा गया",
                    "Explanation save ho gaya",
                  )}
                  {s.termLocked
                    ? t(
                        " · English response saved",
                        " · अंग्रेज़ी उत्तर सहेजा गया",
                        " · English answer save ho gaya",
                      )
                    : ""}
                  {s.clarification === "submitted"
                    ? t(
                        " · Clarification saved",
                        " · स्पष्टीकरण सहेजा गया",
                        " · Clarification save hua",
                      )
                    : s.clarification === "skipped"
                      ? t(
                          " · Clarification skipped",
                          " · स्पष्टीकरण छोड़ा गया",
                          " · Clarification skip hua",
                        )
                      : ""}
                </small>
              </div>
            )}
            {step && !(step === "evaluate" && error && !errorRetryable) && (
              <Button disabled={!!busy} onClick={() => send(step)}>
                {
                  {
                    reveal: t(
                      "Show English question",
                      "अंग्रेज़ी प्रश्न देखें",
                      "English sawaal dekhein",
                    ),
                    evaluate: error
                      ? t("Retry evaluation", "फिर से मूल्यांकन करें", "Evaluation retry karein")
                      : t(
                          "Evaluate responses",
                          "उत्तर जाँचें और परिणाम देखें",
                          "Answers evaluate karein",
                        ),
                    start: t("Begin", "शुरू करें", "Shuru karein"),
                    continue: t("Continue", "आगे बढ़ें", "Aage badhein"),
                  }[step]
                }
                <ArrowRight size={17} />
              </Button>
            )}
          </>
        )}
      </div>
      <div aria-live="polite">
        {busy && s && (
          <Feedback state="loading">
            <strong>{busy}</strong>
            {s.applicationLocked && (
              <small>
                {t(
                  "Your submitted responses stay saved while this step finishes.",
                  "इस चरण के पूरा होने तक आपके जमा उत्तर सुरक्षित रहते हैं।",
                  "Is step ke complete hone tak aapke submitted answers safe hain.",
                )}
              </small>
            )}
          </Feedback>
        )}
        {error && (
          <Feedback state="error">
            {error}{" "}
            {s && step === "evaluate" ? null : s ? (
              t(
                "Retry the current step.",
                "यह चरण फिर आज़माएँ।",
                "Is step ko dobara try karein.",
              )
            ) : (
              <>
                <button
                  className="underline"
                  onClick={() => window.location.reload()}
                >
                  {t("Retry", "फिर कोशिश करें", "Dobara try karein")}
                </button>{" "}
                ·{" "}
                <a className="underline" href="/learn/resume">
                  {t("Resume", "फिर शुरू करें", "Resume karein")}
                </a>{" "}
                ·{" "}
                <a className="underline" href="/learn">
                  {t("Set up a check", "नया आकलन", "Naya check")}
                </a>
              </>
            )}
          </Feedback>
        )}
      </div>
      <small className="mt-6">
        {t(
          "Only submitted responses are saved. Resume on this browser within one hour of setup.",
          "केवल जमा किए गए उत्तर सहेजे जाते हैं। शुरू करने के एक घंटे के भीतर इसी ब्राउज़र से फिर शुरू करें।",
          "Sirf submitted answers save hote hain. Setup ke ek ghante ke andar isi browser mein Resume karein.",
        )}
      </small>
    </section>
  );
}
