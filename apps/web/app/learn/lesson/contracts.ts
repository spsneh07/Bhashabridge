import type { Language } from "../api";
import type { Choice, Format, Snapshot, Command } from "../check/contracts";
export type Mode = Format | "term_only" | "extension";
export type Ref = "rule" | "example" | "terms";
export type Lesson = {
  mode: Mode;
  source_id: string;
  sources: Record<Ref, string>;
  blocks: {
    text: string;
    kind: "illustration" | "fact" | "worked";
    math: string | null;
    refs: Ref[];
  }[];
  visual?: { svg: string; alt: string; refs: Ref[] };
  exercise?: string;
  context?: string;
  example?: string;
  contrasts?: Record<string, string>;
  reflection?: string;
  labels?: string[];
  takeaway?: string;
  refs?: Ref[];
  acknowledgement?: string;
  focus_prompt?: string;
  usage: { latency_ms: number; tokens: number | null }[];
};
export type Support = {
  stage: "support";
  selected: Choice;
  demonstration?: boolean;
  language: Language;
  term: string;
  format: Format | null;
  lesson: Lesson | null;
  cached: Mode[];
  completed: string[];
  canStart: boolean;
  original: string;
  clarification: string | null;
  terminology: string;
};
export type Workspace = { id: string; title: string; page: number } & (
  | Support
  | { stage: "bridgeback"; assessment: Snapshot }
  | { stage: "complete"; language?: Language }
);
export type Mutation =
  | { action: "open" | "finish"; mode: Mode }
  | { action: "start" }
  | { action: "answer"; command: Command };
