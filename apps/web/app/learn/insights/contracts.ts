import type { Language } from "../api";
import type { Choice, Diagnosis, Format, Score } from "../check/contracts";

export type Change = "improved" | "unchanged" | "lower" | "insufficient";
export type Evidence = {
  status: "correct" | "partial" | "incorrect" | "ambiguous" | "contradictory" |
    "missing" | "definition_only";
  response: string | null;
  clarification: string | null;
  excerpt: string | null;
  reasoning: string | null;
  source: string | null;
};
export type Attempt = {
  concept: Score;
  terminology: Score;
  outcome: Diagnosis["outcome"];
  applicationEvidence: Evidence | null;
  terminologyEvidence: Evidence | null;
  misconception: string | null;
  clarificationSkipped: boolean;
};
export type CompleteInsights = {
  state: "complete";
  language: Language;
  topic: string;
  sourceId: string;
  sourceTitle: string | null;
  sourcePage: number | null;
  baseline: Attempt;
  reassessment: Attempt;
  comparison: {
    concept: Change;
    terminology: Change;
    pattern: "both_improved" | "concept_improved" | "terminology_improved" |
      "mixed" | "lower" | "stable_strength" | "persistent_gap" | "inconclusive";
    misconception: "still_evidenced" | "no_longer_evidenced" | "different" | "insufficient";
  };
  journey: {
    recommended: Choice;
    selected: Choice | null;
    override: boolean | null;
    format: Format | null;
    completed: ("concept" | "term_only" | "extension")[];
    combinedCompleted: boolean;
    bridgeBackCompleted: true;
  };
  nextStep: "independent_application" | "term_practice" | "concept_practice" |
    "combined_practice" | "more_evidence";
};
export type Insights = CompleteInsights | {
  state: "baseline" | "support" | "bridgeback" | "unavailable";
  language: Language;
};
