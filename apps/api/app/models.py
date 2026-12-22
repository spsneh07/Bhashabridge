from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Assessment(Strict):
    concept_id: str = Field(min_length=1, max_length=80)
    application: str = Field(max_length=2000)
    terminology: str = Field(max_length=2000)


class Reference(Strict):
    concept_id: str
    source_id: str
    excerpt: str
    application_prompt: str
    terminology_prompt: str
    error_ids: tuple[str, ...]


class Observation(Strict):
    status: Literal["correct", "partial", "incorrect", "ambiguous",
                    "contradictory", "missing"]
    quote: str | None
    source_id: str


class Application(Observation):
    status: Literal["correct", "partial", "incorrect", "ambiguous",
                    "contradictory", "missing", "definition_only"]
    misconception: str | None


class Evidence(Strict):
    application: Application
    terminology: Observation
    source_quote: str


Point = Annotated[int, Field(ge=0, le=2)]


class ConceptScore(Strict):
    score: Point | None
    misconception: str | None = None


class TermScore(Strict):
    score: Point | None


class Thresholds(Strict):
    concept_min: Point = 2
    concept_low: Point = 0
    term_min: Point = 2
    term_low: Point = 0

    @model_validator(mode="after")
    def disjoint(self):
        if self.concept_low >= self.concept_min or self.term_low >= self.term_min:
            raise ValueError("Success and gap ranges overlap")
        return self


class Outcome(StrEnum):
    UNDERSTANDING_DEMONSTRATED = "UNDERSTANDING_DEMONSTRATED"
    LIKELY_LANGUAGE_GAP = "LIKELY_LANGUAGE_GAP"
    POSSIBLE_CONCEPT_GAP = "POSSIBLE_CONCEPT_GAP"
    POSSIBLE_MIXED_GAP = "POSSIBLE_MIXED_GAP"
    INCONCLUSIVE = "INCONCLUSIVE"


class Finding(Strict):
    concept_id: str
    concept: ConceptScore
    terminology: TermScore
    outcome: Outcome
    intervention: Literal["extension", "term_only", "concept", "both", "clarify", "abstain"]
    clarification: str | None
    source_id: str
    policy: Thresholds
    provider: str
