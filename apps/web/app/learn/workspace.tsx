"use client";
import { Generate } from "./generate";
import { useEffect, useRef, useState } from "react";
import {
  BookOpen,
  FileUp,
  Text,
  FlaskConical,
  ChartSpline,
  Zap,
  Atom,
  Check,
  ArrowRight,
  Languages,
} from "lucide-react";
import { Button, Feedback } from "../ui";
import {
  languages,
  prepare,
  type Language,
  type Material,
  type Receipt,
} from "./api";

const tabs = [
  ["Demo lesson", BookOpen],
  ["Upload PDF", FileUp],
  ["Paste text", Text],
] as const;

export default function Workspace({
  demo,
  pilot = false,
  hasMaterial = false,
  candidates,
  providerFreeLocal = false,
}: {
  demo: boolean;
  pilot?: boolean;
  hasMaterial?: boolean;
  candidates: { physics: boolean; chemistry: boolean };
  providerFreeLocal?: boolean;
}) {
  const subjects = [
    "biology",
    "math",
    ...(candidates.physics ? (["physics"] as const) : []),
    ...(candidates.chemistry ? (["chemistry"] as const) : []),
  ] as const;
  const [tab, change] = useState(0),
    [subject, choose] = useState<
      "biology" | "math" | "physics" | "chemistry" | null
    >(demo ? "biology" : null);
  const [lang, select] = useState<Language>("en");
  const [busy, setBusy] = useState(false),
    lock = useRef(false);
  const [result, save] = useState<Receipt>(),
    [error, warn] = useState("");
  const [previous, remember] = useState<Receipt & { upload: boolean }>();
  useEffect(() => {
    if (pilot || !hasMaterial) return;
    let mounted = true;
    fetch("/api/material", {
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    })
      .then((r) => (r.ok ? r.json() : undefined))
      .then((data) => {
        if (mounted) remember(data);
      })
      .catch(() => {});
    return () => {
      mounted = false;
    };
  }, [pilot, hasMaterial]);
  function reset() {
    save(undefined);
    warn("");
  }
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (lock.current || result) return;
    const data = new FormData(e.currentTarget);
    let input: Material;
    if (tab === 0) {
      if (!subject)
        return warn(
          candidates.physics || candidates.chemistry
            ? "Select a subject first."
            : "Select Biology or Mathematics first.",
        );
      input = { kind: subject };
    } else if (tab === 1) {
      const file = data.get("file") as File;
      if (!file?.size || file.size > 5242880)
        return warn("Choose a non-empty PDF up to 5 MiB.");
      input = { kind: "pdf", file };
    } else {
      input = {
        kind: "text",
        text: String(data.get("text")).trim(),
        title: String(data.get("title")).trim(),
      };
      if (!input.title || input.text.length < 60)
        return warn("Add a title and at least 60 characters of readable text.");
    }
    lock.current = true;
    setBusy(true);
    reset();
    try {
      save(await prepare(input, lang));
      remember(undefined);
    } catch (err) {
      warn(
        err instanceof Error && err.constructor === Error
          ? err.message
          : "Couldn’t reach the learning service. Please retry.",
      );
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  return (
    <section className={pilot ? "wrap workspace focusMode" : "wrap workspace"}>
      <div className="setupHeaderRow">
        <div className="eyebrow">
          <i /> {pilot ? "Pilot entry" : "Learning workspace"}
        </div>
        <a href="/learn/resume" className="setupResumeLink">
          Resume
        </a>
      </div>
      <h1>Set up BridgeCheck</h1>
      <p>Choose material, then pick the language you’d like to learn in.</p>
      {providerFreeLocal && (
        <div
          role="status"
          className="mb-6 rounded-lg border border-teal-200 bg-teal-50/70 px-4 py-3 text-sm text-slate-800"
        >
          Running locally in provider-free mode. Interactive evaluation requires
          live mode (<code>start-local.ps1 -Live</code>), or explore the{" "}
          <a href="/offline-demo" className="font-medium underline">
            4-subject offline demo
          </a>{" "}
          with zero API calls.
        </div>
      )}
      {previous && !result && (
        <details className="mb-6">
          <summary>
            Continue setup · {previous.title} · {languages[previous.language]}
          </summary>
          <Generate receipt={previous} upload={previous.upload} />
        </details>
      )}
      <form
        onSubmit={submit}
        onChange={reset}
        className="setupGrid"
      >
        <fieldset className="panel" disabled={busy}>
          <legend className="sr-only">Learning material</legend>
          <h3>1. Choose material</h3>
          <div className="switch">
            {tabs.slice(0, pilot ? 1 : 3).map(([name, Icon], i) => (
              <button
                key={name}
                type="button"
                aria-pressed={tab === i}
                onClick={() => {
                  change(i);
                  reset();
                }}
              >
                <Icon size={17} />
                {name}
              </button>
            ))}
          </div>
          {tab === 0 ? (
            <>
              <div className="subjectGrid">
                {subjects.map((id) => {
                  const Icon =
                    id === "math"
                      ? ChartSpline
                      : id === "physics"
                        ? Zap
                        : id === "chemistry"
                          ? Atom
                          : FlaskConical;
                  const title =
                    id === "biology"
                      ? "Biology"
                      : id === "math"
                        ? "Mathematics"
                        : id === "physics"
                          ? "Physics"
                          : "Chemistry";
                  const subtitle = pilot
                    ? id === "biology"
                      ? "Two solutions · Membrane"
                      : id === "math"
                        ? "Motion & time"
                        : id === "physics"
                          ? "Circuits · Voltage & current"
                          : "Reaction stoichiometry"
                    : id === "biology"
                      ? "Osmosis · Two solutions"
                      : id === "math"
                        ? "Derivative · Motion & time"
                        : id === "physics"
                          ? "Ohm's law · Circuits"
                          : "Limiting reactant · Stoichiometry";
                  const isCandidate = id === "physics" || id === "chemistry";
                  return (
                    <label className="choice" key={id}>
                      <input
                        className="sr-only"
                        type="radio"
                        name="subject"
                        checked={subject === id}
                        onChange={() => choose(id)}
                      />
                      <Icon aria-hidden />
                      <span>
                        <b>
                          {title}
                          {isCandidate && (
                            <em className="choiceBadge">Dev</em>
                          )}
                        </b>
                        <small>{subtitle}</small>
                      </span>
                      {subject === id && <Check aria-hidden />}
                    </label>
                  );
                })}
              </div>
              <small className="setupHintFoot">
                You’ll explain your reasoning before seeing the English
                question.
              </small>
            </>
          ) : (
            <>
              {tab === 1 ? (
                <label>
                  Readable PDF · 1–30 pages · up to 5 MiB
                  <input
                    required
                    type="file"
                    name="file"
                    accept=".pdf,application/pdf"
                  />
                </label>
              ) : (
                <>
                  <label>
                    Lesson title
                    <input required name="title" maxLength={120} />
                  </label>
                  <label>
                    Passage
                    <textarea
                      required
                      rows={5}
                      name="text"
                      maxLength={80000}
                      placeholder="Paste at least 60 characters of course material"
                    />
                  </label>
                </>
              )}
              <small className="setupHintFoot">
                Use sample material without personal details. Uploaded sources
                support assessment only. Guided lessons and BridgeBack require a
                demo.
              </small>
            </>
          )}
        </fieldset>
        <fieldset className="panel" disabled={busy}>
          <legend className="sr-only">Language and validation</legend>
          <h3>2. Learning language</h3>
          <div className="langGrid">
            {(Object.keys(languages) as Language[]).map((key) => (
              <label className="langCard" key={key}>
                <input
                  type="radio"
                  name="language"
                  className="sr-only"
                  checked={key === lang}
                  onChange={() => select(key)}
                />
                <div className="langCardBody">
                  <strong>{languages[key]}</strong>
                  <span lang={key === "hi" ? "hi" : "en"}>
                    {key === "en"
                      ? "Explain your reasoning in English."
                      : key === "hi"
                        ? "अपना तर्क हिन्दी में समझाएँ।"
                        : "Apna logic Hinglish mein likhein."}
                  </span>
                </div>
                {key === lang && (
                  <Check size={18} className="langCardCheck" aria-hidden />
                )}
              </label>
            ))}
          </div>
          <div className="setupNoteRow">
            <Languages size={18} aria-hidden />
            <small>
              Explain in your own words, including Romanized Hindi. Technical
              terms stay in English.
            </small>
          </div>
          <div className="setupSummaryRow">
            <span>
              {result
                ? "Ready to generate"
                : tab === 0 && !subject
                  ? "Choose a subject to continue"
                  : `${tab === 0 && subject ? subject[0].toUpperCase() + subject.slice(1) : tab === 1 ? "PDF upload" : "Pasted text"} · ${languages[lang]}`}
            </span>
            <span>{result ? 2 : tab === 0 && !subject ? 0 : 1} / 2</span>
          </div>
          <progress
            className="w-full my-3"
            aria-label="Setup steps completed"
            max={2}
            value={result ? 2 : tab === 0 && !subject ? 0 : 1}
          />
          <Button className="w-full" disabled={!!result}>
            {result ? "Material ready" : error ? "Try again" : "Check material"}{" "}
            <ArrowRight size={18} />
          </Button>
          <div aria-live="polite">
            {busy ? (
              <Feedback state="loading">Checking material…</Feedback>
            ) : error ? (
              <Feedback state="error">{error}</Feedback>
            ) : result ? (
              <Feedback state="success">
                <b>{result.title}</b>
                <br />
                {result.page_count} page(s) · {languages[result.language]}
                <br />
                Ready to generate your questions.
              </Feedback>
            ) : (
              <Feedback state="empty">
                Use sample material only. Avoid personal details.
              </Feedback>
            )}
          </div>
        </fieldset>
      </form>
      {result && <Generate receipt={result} upload={tab !== 0} />}
    </section>
  );
}
