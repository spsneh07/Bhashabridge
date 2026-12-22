import type { Language } from "../api";
export type Choice =
  "term_only" | "concept" | "both" | "extension" | "learner_choice";
export type Format = "story" | "visual" | "steps";
export type Selection = { choice: Choice; format?: Format };
export type Score = 0 | 1 | 2 | null;
export type Diagnosis = {
  concept: Score;
  terminology: Score;
  outcome:
    | "UNDERSTANDING_DEMONSTRATED"
    | "LIKELY_LANGUAGE_GAP"
    | "POSSIBLE_CONCEPT_GAP"
    | "POSSIBLE_MIXED_GAP"
    | "INCONCLUSIVE";
  uncertain: boolean;
  evidence: { application: string | null; terminology: string | null };
  responses: {
    application: string;
    terminology: string;
    clarification: string | null;
    axis: "application" | "terminology" | null;
  };
  reasoning: string | null;
  misconception: string | null;
  selected: Choice | null;
  format: Format | null;
  readOnly: boolean;
  source?: {
    id: string;
    quote: string;
    term: string;
    title?: string;
    provenance?: "bhashabridge_demo" | "learner_document";
  };
  recommendation: {
    recommended: Choice;
    choices: Choice[];
    formats: Format[];
    available: boolean;
    enforced: false;
    provisional: true;
  };
};
export type Snapshot = {
  id: string;
  title: string;
  language: Language;
  page: number;
  state:
    | "MATERIAL_READY"
    | "APPLICATION_PENDING"
    | "APPLICATION_SUBMITTED"
    | "TERMINOLOGY_PENDING"
    | "TERMINOLOGY_SUBMITTED"
    | "DIAGNOSIS_READY"
    | "CLARIFICATION_PENDING"
    | "INTERVENTION_READY";
  question?: string;
  clarificationContext?: {
    axis: "application" | "terminology";
    scenario: string;
  };
  applicationLocked: boolean;
  termLocked: boolean;
  clarification: "none" | "pending" | "skipped" | "submitted";
  diagnosis?: Diagnosis;
};
export type Action =
  | "create"
  | "start"
  | "application"
  | "reveal"
  | "terminology"
  | "evaluate"
  | "continue"
  | "clarification"
  | "skip"
  | "select";
export type Command = {
  action: Action;
  selection?: Selection;
  id?: string;
  text?: string;
  page?: number;
  concept?: string;
};
