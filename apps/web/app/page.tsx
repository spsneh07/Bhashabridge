import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Languages,
  Layers,
  BookmarkCheck,
  Repeat2,
} from "lucide-react";
import Example from "./example";
import { Button } from "./ui";

function Start() {
  return (
    <Button asChild>
      <Link href="/learn">
        Start Learning <ArrowRight size={18} />
      </Link>
    </Button>
  );
}
export default function Home() {
  return (
    <>
      <section className="hero">
        <div className="wrap split">
          <div>
            <div className="eyebrow">
              <i /> Multilingual learning
            </div>
            <h1>
              Understand <br />
              the concept.
              <br />
              <span>
                Bridge the <br />
                language gap.
              </span>
            </h1>
            <p>
              Explain what you know in the language you’re comfortable with.
              Discover where you need support and learn in a way that works for
              you.
            </p>
            <div className="flex flex-wrap gap-3">
              <Start />
              <Button variant="outline" asChild>
                <Link href="/offline-demo">
                  <BookOpen size={18} /> 4-Subject Synthetic Demo
                </Link>
              </Button>
            </div>
            <p className="text-sm opacity-80 mt-3 max-w-xl">
              <strong>Start Learning</strong> opens the interactive workspace.{" "}
              <strong>4-Subject Synthetic Demo</strong> runs offline across
              Biology, Math, Physics, and Chemistry with zero API calls.
            </p>
            <div className="langs">
              English <em /> <span lang="hi">हिन्दी</span> <em /> Hinglish
            </div>
          </div>
          <Example />
        </div>
      </section>
      <section className="wrap spaceBlock" aria-labelledby="journey-title">
        <div className="eyebrow">The learning loop</div>
        <h2 id="journey-title">From explanation to confident recall.</h2>
        <div className="journeyStrip">
          {[
            ["01 · Check", "BridgeCheck", "Predict and explain in your language before answering the English term.", BookOpen],
            ["02 · Bridge", "TermBridge & PersonaClass", "Target only what is needed—vocabulary, reasoning, or both.", Languages],
            ["03 · Apply", "BridgeBack", "Test the same idea on a fresh, independent scenario.", Repeat2],
            ["04 · Reflect", "Insights & Report", "Compare separate concept and term scores with SourceTrace.", BookmarkCheck],
          ].map(([step, title, desc, Icon]) => {
            const StepIcon = Icon as typeof BookOpen;
            return (
              <article className="journeyCard" key={String(step)}>
                <div className="journeyIcon">
                  <StepIcon size={19} aria-hidden />
                </div>
                <span className="journeyStepNum">{String(step)}</span>
                <h3>{String(title)}</h3>
                <p>{String(desc)}</p>
              </article>
            );
          })}
        </div>
      </section>
      <section id="how" className="wrap spaceBlock">
        <div className="eyebrow">How it works</div>
        <h2>One wrong word can hide a right idea.</h2>
        <p>
          A student might explain how to divide a snack equally in Hindi and
          still choose “double” in English. BridgeCheck looks at the reasoning
          and the English term separately.
        </p>
        <ol className="grid md:grid-cols-3 gap-6">
          {[
            [
              "Explain in your words",
              "Choose a lesson and predict what happens. Explain why in English, Hindi or Hinglish.",
            ],
            [
              "Recognize the term",
              "Lock your explanation before answering a separate English terminology question.",
            ],
            [
              "Choose your next step",
              "Review your provisional finding. Follow the suggestion or pick another way to practice.",
            ],
          ].map(([a, b], i) => (
            <li className="howCard" key={a}>
              <b>0{i + 1}</b>
              <h3>{a}</h3>
              <p>{b}</p>
            </li>
          ))}
        </ol>
      </section>
      <section id="support">
        <div className="wrap spaceBlock">
          <div className="eyebrow">Learning tools</div>
          <h2>Practice what needs attention.</h2>
          <div className="grid md:grid-cols-2 gap-5">
            <article className="toolCard">
              <Languages />
              <h3>TermBridge</h3>
              <p>
                Connect your own explanation to the English term and compare
                words that are easy to mix up.
              </p>
            </article>
            <article className="toolCard">
              <Layers />
              <h3>PersonaClass</h3>
              <p>
                Explore the idea through a story, a labelled visual or a
                step-by-step explanation. Switch formats as you go.
              </p>
            </article>
            <article className="toolCard">
              <BookmarkCheck />
              <h3>SourceTrace</h3>
              <p>Check a claim against the passage that supports it.</p>
            </article>
            <article className="toolCard">
              <Repeat2 />
              <h3>BridgeBack</h3>
              <p>
                Try a fresh scenario. Learning Insights compares your reasoning
                and terminology before and after practice.
              </p>
            </article>
          </div>
        </div>
      </section>
      <section className="end">
        <h2>Start with a familiar subject.</h2>
        <Start />
      </section>
    </>
  );
}
