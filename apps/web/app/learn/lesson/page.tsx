"use client";
import { topicLabel } from "../topic-label";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChartSpline,
  ListOrdered,
  Languages,
  Lightbulb,
  LibraryBig,
} from "lucide-react";
import { Button, Feedback, PanelSkeleton } from "../../ui";
import { languages, type Language } from "../api";
import { feedback } from "../check/feedback";
import { Assessment } from "../check/assessment";
import {
  explanation,
  protectHistory,
  readFailure,
  WorkflowFailure,
} from "../check/request";
import type { Command } from "../check/contracts";
import type { Workspace, Mutation, Mode } from "./contracts";
import { Content, type FormatProgress } from "./content";
import "./lesson.css";

async function load(data?: Mutation & { id: string }): Promise<Workspace> {
  const res = await fetch("/api/lesson", {
    method: data ? "POST" : "GET",
    headers: { "Content-Type": "application/json" },
    body: data ? JSON.stringify(data) : undefined,
    cache: "no-store",
    signal: AbortSignal.timeout(data ? 115000 : 20000),
  });
  if (!res.ok) throw await readFailure(res);
  return res.json();
}
const icons = {
  story: BookOpen,
  visual: ChartSpline,
  steps: ListOrdered,
  term_only: Languages,
  extension: Lightbulb,
};
const modes: Mode[] = ["story", "visual", "steps", "term_only", "extension"];
export default function LessonPage() {
  const [w, show] = useState<Workspace>();
  const transfer = useCallback(async (command?: Command) => {
    const state = await load(
      command?.id ? { id: command.id, action: "answer", command } : undefined,
    );
    if (state.stage === "bridgeback") return state.assessment;
    if (state.stage === "complete") {
      // The authorized workspace replaces the assessment without a reload or retry.
      show(state);
      return null;
    }
    throw new WorkflowFailure(409, "invalid_transition");
  }, []);
  const [busy, set] = useState(true),
    [error, warn] = useState("");
  const [confirm, ask] = useState(false);
  const [progressBySession, setProgressBySession] = useState<{
    id: string;
    modes: Partial<Record<Mode, FormatProgress>>;
  }>({ id: "", modes: {} });
  const getProgress = (sessionId: string, mode: Mode): FormatProgress => {
    if (progressBySession.id !== sessionId) {
      return { step: 0, showAll: false, diagramLabel: 0 };
    }
    return progressBySession.modes[mode] ?? { step: 0, showAll: false, diagramLabel: 0 };
  };
  const updateProgress = (sessionId: string, mode: Mode, patch: Partial<FormatProgress>) => {
    setProgressBySession((current) => {
      const baseModes = current.id === sessionId ? current.modes : {};
      const prev = baseModes[mode] ?? { step: 0, showAll: false, diagramLabel: 0 };
      return { id: sessionId, modes: { ...baseModes, [mode]: { ...prev, ...patch } } };
    });
  };
  const [retryData, setRetryData] = useState<
    (Mutation & { id: string }) | null
  >(null);
  const [retryLanguage, setRetryLanguage] = useState<Language>();
  const lock = useRef(false);
  const refresh = useCallback(async (data?: Mutation & { id: string }) => {
    if (lock.current) return;
    lock.current = true;
    set(true);
    warn("");
    ask(false);
    try {
      show(await load(data));
      setRetryData(null);
      setRetryLanguage(undefined);
    } catch (code) {
      let saved: Workspace | undefined;
      if (data)
        try {
          saved = await load();
        } catch {}
      show(saved);
      const retryableLesson =
        data?.action === "open" &&
        code instanceof WorkflowFailure &&
        ["provider_timeout", "service_unavailable"].includes(code.code);
      setRetryData(data && retryableLesson ? data : null);
      setRetryLanguage(
        saved?.stage === "support"
          ? saved.language
          : code instanceof WorkflowFailure
            ? code.language
            : undefined,
      );
      const responsesPreserved =
        saved?.stage === "support" &&
        Boolean(
          saved.id === data?.id && saved.selected &&
            saved.original.trim() &&
            saved.terminology.trim(),
        );
      warn(
        code instanceof WorkflowFailure && code.status === 422 && !code.code
          ? "Guided lessons require a verified demo topic and supported format."
          : explanation(
              code,
              saved?.stage === "support" ? saved.language : undefined,
              responsesPreserved,
              data?.action === "open" ? "lesson" : "other",
            ),
      );
    } finally {
      set(false);
      lock.current = false;
    }
  }, []);
  useEffect(() => {
    const timer = window.setTimeout(() => void refresh(), 0);
    function visible() {
      if (!document.hidden) window.location.reload();
    }
    const cleanup = protectHistory();
    document.addEventListener("visibilitychange", visible);
    return () => {
      clearTimeout(timer);
      cleanup();
      document.removeEventListener("visibilitychange", visible);
    };
  }, [refresh]);
  if (w?.stage === "bridgeback")
    return <Assessment transfer request={transfer} />;
  if (w?.stage === "complete") {
    const { t } = feedback(w.language ?? "en");
    return (
      <section
        className="wrap focusMode completeWrap"
        lang={w.language === "hi" ? "hi" : "en"}
      >
        <div className="panel completeCard">
          <div className="completeBadge" aria-hidden="true">
            <CheckCircle2 size={28} />
          </div>
          <div className="eyebrow">
            {t("Journey complete", "यात्रा पूरी हुई", "Journey complete")}
          </div>
          <h1>
            {t(
              "BridgeBack complete",
              "BridgeBack पूरा हुआ",
              "BridgeBack poora hua",
            )}
          </h1>
          <p className="completeLead">
            {t(
              "Your independent responses are saved for this session. Review your before-and-after comparison and source evidence in Learning Insights.",
              "आपके स्वतंत्र उत्तर इस सत्र में सहेजे गए हैं। Learning Insights में पहले और बाद की तुलना व स्रोत प्रमाण देखें।",
              "Independent answers is session mein save ho gaye. Learning Insights mein before/after comparison aur source evidence dekhein.",
            )}
          </p>
          <ol
            className="completeSteps"
            aria-label={t(
              "Completed journey steps",
              "पूरे हुए यात्रा चरण",
              "Completed journey steps",
            )}
          >
            <li>
              <CheckCircle2 size={16} aria-hidden="true" />
              <span>
                {t("BridgeCheck saved", "BridgeCheck सहेजा", "BridgeCheck saved")}
              </span>
            </li>
            <li>
              <CheckCircle2 size={16} aria-hidden="true" />
              <span>
                {t("BridgeBack saved", "BridgeBack सहेजा", "BridgeBack saved")}
              </span>
            </li>
            <li>
              <ArrowRight size={16} aria-hidden="true" />
              <span>
                {t(
                  "Ready for Insights",
                  "Insights के लिए तैयार",
                  "Insights ke liye ready",
                )}
              </span>
            </li>
          </ol>
          <div className="completeMeta">
            <span>{w.title}</span>
            <span>·</span>
            <span>{languages[w.language ?? "en"]}</span>
          </div>
          <div className="completeActions">
            <Button asChild>
              <a href="/learn/insights">
                {t(
                  "View Learning Insights",
                  "सीखने की जानकारी देखें",
                  "Learning Insights dekhein",
                )}
                <ArrowRight size={17} aria-hidden="true" />
              </a>
            </Button>
            <Button variant="outline" asChild>
              <a href="/learn">
                {t(
                  "Set up a new check",
                  "नया आकलन शुरू करें",
                  "Naya check shuru karein",
                )}
              </a>
            </Button>
            <a className="completeSecondaryLink" href="/learn/resume">
              {t("Resume options", "सत्र विकल्प", "Resume options")}
            </a>
          </div>
        </div>
      </section>
    );
  }
  if (!w)
    return (
      <section className={busy ? "wrap focusMode studio-loading" : "wrap focusMode check"}>
        {busy ? (
          <PanelSkeleton label="Restoring your workspace…" rows={4} />
        ) : (
          <Feedback state="error">
            {error}{" "}
            <button
              onClick={() => void refresh(retryData ?? undefined)}
            >
              {feedback(retryLanguage ?? "en").t(
                retryData ? "Retry lesson generation" : "Retry",
                retryData ? "पाठ फिर से बनाने की कोशिश करें" : "फिर कोशिश करें",
                retryData
                  ? "Lesson dobara banane ki koshish karein"
                  : "Dobara try karein",
              )}
            </button>{" "}
            ·{" "}
            <a href="/learn/resume">Resume</a> ·{" "}
            <a href="/learn">Set up a check</a>
          </Feedback>
        )}
      </section>
    );
  const { t, formats, paths } = feedback(w.language);
  const l = w.lesson,
    both = w.selected === "both",
    free = w.selected === "learner_choice";
  const conceptDone = w.completed.includes("concept");
  const preferred: Mode =
    w.selected === "extension"
      ? "extension"
      : w.selected === "term_only" ||
          (both && conceptDone && !w.completed.includes("term_only"))
        ? "term_only"
        : (w.format ?? "story");
  const current = l?.mode ?? preferred;
  const done = w.completed.includes(
    current === "term_only" || current === "extension" ? current : "concept",
  );
  const names = {
    ...formats,
    term_only: paths.term_only,
    extension: paths.extension,
  };
  const options = modes.filter(
    (m) =>
      free ||
      (both && m !== "extension") ||
      w.selected === m ||
      (w.selected === "concept" && m !== "term_only" && m !== "extension"),
  );
  function act(data: Mutation) {
    if (w) void refresh({ ...data, id: w.id });
  }
  const open = (mode: Mode) => act({ action: "open", mode });
  const objective =
    current === "term_only"
      ? names.term_only[1]
      : current === "extension"
        ? names.extension[1]
        : w.term === "osmosis"
          ? t(
              "Predict net water movement across a selective membrane.",
              "चयनात्मक झिल्ली के आर-पार पानी के शुद्ध बहाव की दिशा जानें।",
              "Selective membrane ke across net water flow ki direction samjhein.",
            )
          : w.term === "ohms_law" || w.term.toLowerCase() === "ohm's law"
            ? t(
                "Use V = I × R at constant temperature to find voltage, current, or resistance.",
                "स्थिर तापमान पर V = I × R से वोल्टता, धारा या प्रतिरोध निकालें।",
                "Constant temperature par V = I × R se voltage, current, ya resistance nikalein.",
              )
            : w.term === "limiting_reactant" ||
                w.term.toLowerCase() === "limiting reactant"
              ? t(
                  "Compare moles divided by stoichiometric coefficient to find the limiting reactant.",
                  "सीमांत अभिकारक खोजने के लिए मोल / गुणांक अनुपात की तुलना करें।",
                  "Limiting reactant dhoondhne ke liye moles / stoichiometric coefficient compare karein.",
                )
              : t(
                  "Find instantaneous velocity from the slope of a position graph.",
                  "स्थिति के ग्राफ़ की ढाल से उस क्षण का वेग निकालें।",
                  "Position graph ki slope se instantaneous velocity nikalein.",
                );
  return (
    <section
      className="wrap focusMode studio"
      lang={w.language === "hi" ? "hi" : "en"}
    >
      <div className="studioBar">
        <strong>
          <LibraryBig size={21} /> BhashaBridge
        </strong>
        <span>{languages[w.language]}</span>
        <a href="/learn/check">
          {t("Review choice", "विकल्प देखें", "Choice dekhein")}
        </a>
      </div>
      <div className="spread">
        <aside className="sidebarCard">
          <div className="eyebrow">
            {t("Learning path", "सीखने का क्रम", "Learning path")}
          </div>
          <h2>{paths[w.selected][0]}</h2>
          {(() => {
            const required = both ? 2 : 1;
            const completedCount = both
              ? ["concept", "term_only"].filter((k) =>
                  w.completed.includes(k),
                ).length
              : w.completed.length > 0
                ? 1
                : 0;
            const guideText = w.canStart
              ? t(
                  "All required activities are done. Start BridgeBack when ready.",
                  "सभी ज़रूरी अभ्यास पूरे हैं। तैयार हों तो BridgeBack शुरू करें।",
                  "Zaroori activities complete hain. Ready hon to BridgeBack shuru karein.",
                )
              : both && conceptDone && !w.completed.includes("term_only")
                ? t(
                    "Next: Open TermBridge to practise the English term.",
                    "अगला: अंग्रेज़ी शब्द के अभ्यास के लिए TermBridge खोलें।",
                    "Next: English term practice ke liye TermBridge kholein.",
                  )
                : t(
                    "Explore this lesson, then mark it complete when ready.",
                    "इस पाठ को समझें और तैयार होने पर पूरा चिह्नित करें।",
                    "Lesson explore karein aur ready hone par complete mark karein.",
                  );
            return (
              <>
                <div className="sidebarProgress">
                  <div className="sidebarProgressRow">
                    <span>
                      {t("Progress", "प्रगति", "Progress")}
                    </span>
                    <strong>
                      {completedCount} / {required}{" "}
                      {t("done", "पूरा", "done")}
                    </strong>
                  </div>
                  <progress
                    className="w-full"
                    aria-label={t(
                      "Required activities completed",
                      "पूरे हुए आवश्यक अभ्यास",
                      "Required activities completed",
                    )}
                    max={required}
                    value={completedCount}
                  />
                </div>
                <p className="sidebarGuide">{guideText}</p>
              </>
            );
          })()}
          {both && (
            <p className="sidebarSeq">
              {t(
                "1 · Explore the idea → 2 · Practise the term",
                "१ · विचार समझें → २ · शब्द का अभ्यास",
                "1 · Idea samjhein → 2 · Term practice",
              )}
            </p>
          )}
          <nav
            aria-label={t(
              "Teaching formats",
              "सीखने के तरीके",
              "Learning formats",
            )}
          >
            {options.map((m) => {
              const Icon = icons[m];
              const isModeDone = w.completed.includes(
                m === "term_only" || m === "extension" ? m : "concept",
              );
              return (
                <button
                  key={m}
                  disabled={
                    busy ||
                    l?.mode === m ||
                    (both && m === "term_only" && !conceptDone)
                  }
                  aria-current={m === current ? "step" : undefined}
                  onClick={() => open(m)}
                >
                  <Icon size={19} />
                  <span>{names[m][0]}</span>
                  {isModeDone ? (
                    <small className="navDoneBadge">
                      <CheckCircle2 size={13} aria-hidden="true" />
                      {t("Done", "पूरा", "Done")}
                    </small>
                  ) : (
                    w.cached.includes(m) && (
                      <small>{t("Saved", "सहेजा", "Saved")}</small>
                    )
                  )}
                </button>
              );
            })}
          </nav>
          <small className="sidebarNote">
            {t(
              "Switching formats keeps your progress.",
              "तरीका बदलने पर प्रगति सुरक्षित रहेगी।",
              "Format badalne par progress saved rahegi.",
            )}
          </small>
          {w.completed.map((k) => (
            <strong key={k} className="completed">
              <CheckCircle2 size={17} />{" "}
              {paths[k as "concept" | "extension" | "term_only"][0]} ·{" "}
              {t("Done", "पूरा", "Done")}
            </strong>
          ))}
        </aside>
        <article className="panel" aria-busy={busy}>
          <div className="eyebrow">{names[current][0]}</div>
          {l?.mode !== "term_only" && <h1>{topicLabel(w.term, w.language)}</h1>}
          <p className="goal">{objective}</p>
          {error && <Feedback state="error">{error}</Feedback>}
          {busy && (
            <Feedback state="loading">
              {t(
                "Updating your lesson…",
                "पाठ तैयार हो रहा है…",
                "Lesson update ho raha hai…",
              )}
            </Feedback>
          )}
          {l ? (
            <Content
              key={`${w.id}:${l.mode}`}
              lesson={l}
              w={w}
              title={w.title}
              page={w.page}
              progress={getProgress(w.id, l.mode)}
              onProgressChange={(patch) => updateProgress(w.id, l.mode, patch)}
            />
          ) : (
            <>
              <p className="intro">
                {t(
                  "Your progress is saved in this session.",
                  "आपकी प्रगति इस सत्र में सहेजी जाती है।",
                  "Progress is session mein save hogi.",
                )}
              </p>
              {!retryData && (
                <Button disabled={busy} onClick={() => open(current)}>
                  {t("Begin", "शुरू करें", "Shuru karein")} · {names[current][0]}{" "}
                  <ArrowRight size={17} />
                </Button>
              )}
            </>
          )}
          {retryData && (
            <button
              disabled={busy}
              onClick={() => void refresh(retryData)}
              className="underline"
            >
              {t(
                "Retry lesson generation",
                "पाठ फिर से बनाने की कोशिश करें",
                "Lesson dobara banane ki koshish karein",
              )}
            </button>
          )}
          {l && (
            <div className="handoff">
              {!done && (
                <Button
                  disabled={busy}
                  onClick={() => act({ action: "finish", mode: current })}
                >
                  {t(
                    "Mark activity complete",
                    "अभ्यास पूरा करें",
                    "Activity complete karein",
                  )}{" "}
                  <CheckCircle2 size={18} />
                </Button>
              )}
              {both &&
                conceptDone &&
                !w.completed.includes("term_only") &&
                current !== "term_only" && (
                  <Button disabled={busy} onClick={() => open("term_only")}>
                    TermBridge <ArrowRight size={17} />
                  </Button>
                )}
              {w.canStart && (
                <>
                  <h2>BridgeBack</h2>
                  <p>
                    {t(
                      "Try a fresh scenario. Explain your reasoning first, then identify the English term. Your earlier answers and lessons will be hidden during this check.",
                      "नए उदाहरण में पहले तर्क समझाएँ, फिर अंग्रेज़ी शब्द पहचानें। इस दौरान पिछले उत्तर और पाठ छिपे रहेंगे।",
                      "Naye example mein pehle reasoning samjhayein, phir English term pehchanein. Pichhle answers aur lessons check ke dauran hidden rahenge.",
                    )}
                  </p>
                  {confirm ? (
                    <div className="flex flex-wrap gap-3">
                      <Button
                        disabled={busy}
                        onClick={(event) => {
                          if (event.detail <= 1) act({ action: "start" });
                        }}
                      >
                        {t(
                          "Start BridgeBack",
                          "BridgeBack शुरू करें",
                          "BridgeBack shuru karein",
                        )}
                      </Button>
                      <Button variant="outline" onClick={() => ask(false)}>
                        {t("Keep reviewing", "अभी दोहराएँ", "Review karein")}
                      </Button>
                    </div>
                  ) : (
                    <Button
                      disabled={busy}
                      onClick={(event) => {
                        if (event.detail <= 1) ask(true);
                      }}
                    >
                      {t(
                        "Ready for BridgeBack",
                        "BridgeBack के लिए तैयार",
                        "BridgeBack ke liye ready",
                      )}
                      <ArrowRight size={17} />
                    </Button>
                  )}
                </>
              )}
            </div>
          )}
        </article>
      </div>
    </section>
  );
}
