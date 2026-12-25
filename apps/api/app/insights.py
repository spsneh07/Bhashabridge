"""Read-only comparison of two closed, independent attempts."""
from typing import Annotated, Literal

from pydantic import Field

from .adapters import canonicalize_misconception, get_adapter, misconception_in_pair
from .languages import Language
from .learning import recommendation
from .models import Outcome, Point, Strict
from .teaching import Choice, Format, safe_quote
from .workflow import Session, State

Change = Literal["improved", "unchanged", "lower", "insufficient"]
Pattern = Literal["both_improved", "concept_improved", "terminology_improved",
                  "mixed", "lower", "stable_strength", "persistent_gap", "inconclusive"]
Status = Literal["correct", "partial", "incorrect", "ambiguous", "contradictory",
                 "missing", "definition_only"]
Activity = Literal["concept", "term_only", "extension"]
NEXT = {
    Outcome.UNDERSTANDING_DEMONSTRATED: "independent_application",
    Outcome.LIKELY_LANGUAGE_GAP: "term_practice",
    Outcome.POSSIBLE_CONCEPT_GAP: "concept_practice",
    Outcome.POSSIBLE_MIXED_GAP: "combined_practice",
    Outcome.INCONCLUSIVE: "more_evidence",
}


class Evidence(Strict):
    status: Status
    response: str | None
    clarification: str | None
    excerpt: str | None
    reasoning: str | None
    source: str | None


class Attempt(Strict):
    concept: Point | None
    terminology: Point | None
    outcome: Outcome
    applicationEvidence: Evidence | None
    terminologyEvidence: Evidence | None
    misconception: str | None
    clarificationSkipped: bool


class Journey(Strict):
    recommended: Choice
    selected: Choice | None
    override: bool | None
    format: Format | None
    completed: list[Activity]
    combinedCompleted: bool
    bridgeBackCompleted: Literal[True] = True


class Comparison(Strict):
    concept: Change
    terminology: Change
    pattern: Pattern
    misconception: Literal["still_evidenced", "no_longer_evidenced", "different", "insufficient"]


class Complete(Strict):
    state: Literal["complete"] = "complete"
    language: Language
    topic: str
    sourceId: str
    sourceTitle: str | None
    sourcePage: int | None
    baseline: Attempt
    reassessment: Attempt
    comparison: Comparison
    journey: Journey
    nextStep: Literal["independent_application", "term_practice", "concept_practice",
                      "combined_practice", "more_evidence"]


class Pending(Strict):
    state: Literal["baseline", "support", "bridgeback", "unavailable"]
    language: Language


Insights = Annotated[Complete | Pending, Field(discriminator="state")]


def change(before, after) -> Change:
    if before is None or after is None:
        return "insufficient"
    if before == after:
        return "unchanged"
    return "improved" if after > before else "lower"


def pattern(concept, term, final) -> Pattern:
    changes = {concept, term}
    if "insufficient" in changes:
        return "inconclusive"
    if "lower" in changes:
        return "mixed" if "improved" in changes else "lower"
    if concept == term == "improved":
        return "both_improved"
    if concept == "improved":
        return "concept_improved"
    if term == "improved":
        return "terminology_improved"
    if final == Outcome.INCONCLUSIVE:
        return "inconclusive"
    return "stable_strength" if final == Outcome.UNDERSTANDING_DEMONSTRATED else "persistent_gap"


def excerpt(value):
    safe = safe_quote(value)
    return safe[:240] if safe and safe.strip() else None


def evidence(s, axis):
    if not s.evidence or s.evidence.source_quote != s.pair.quote:
        return None
    item = getattr(s.evidence, axis)
    response = getattr(s, axis)
    extra = s.clarification if s.axis == axis else None
    source = getattr(item, "source_quote", s.evidence.source_quote)
    if item.source_id != s.pair.excerpt_id or not source or source not in s.pair.quote:
        return None

    def verified(value):
        if value and (value in response or value in (extra or "")):
            return excerpt(value)
        return None

    details = getattr(item, "details", None)
    reason = getattr(details, "reasoning_quote", None) if getattr(details, "reasoning_present", False) else None
    return Evidence(status=item.status, response=excerpt(response), clarification=excerpt(extra),
                    excerpt=verified(item.quote), reasoning=verified(reason), source=safe_quote(source))


def attempt(s):
    f = s.finding
    app = evidence(s, "application")
    raw_error = f.concept.misconception
    error = canonicalize_misconception(s.pair.concept, raw_error)
    ev_raw = s.evidence.application.misconception if s.evidence else None
    ev_error = canonicalize_misconception(s.pair.concept, ev_raw)
    reliable = (app and app.excerpt and app.source and app.status == "incorrect"
                and f.concept.score == 0 and misconception_in_pair(s.pair, raw_error)
                and error == ev_error)
    return Attempt(concept=f.concept.score, terminology=f.terminology.score, outcome=f.outcome,
                   applicationEvidence=app, terminologyEvidence=evidence(s, "terminology"),
                   misconception=error if reliable else None, clarificationSkipped=s.clarification_skipped)


def misconception(before, after):
    if not before.misconception:
        return "insufficient"
    if after.misconception:
        return "still_evidenced" if before.misconception == after.misconception else "different"
    app = after.applicationEvidence
    if after.concept == 2 and app and app.status == "correct" and app.excerpt and app.source:
        return "no_longer_evidenced"
    return "insufficient"


def insights(s: Session) -> Insights:
    def pending(state):
        return Pending(state=state, language=s.language)

    if s.state != State.INTERVENTION_READY:
        return pending("baseline")
    child = s.transfer
    if not child:
        adapter = get_adapter(s.pair.concept)
        demo_doc = adapter.document if adapter else None
        is_dynamic_demo = bool(
            demo_doc
            and s.live
            and s.seen_signatures
            and s.pair.excerpt_id == demo_doc.pages[0].excerpt_id
            and s.pair.quote in demo_doc.pages[0].text
        )
        return pending("support" if (not s.generated or is_dynamic_demo) else "unavailable")
    if child.state != State.INTERVENTION_READY:
        return pending("bridgeback")
    adapter = get_adapter(s.pair.concept)
    demo_doc = adapter.document if adapter else None
    demo_match = bool(
        demo_doc
        and s.live
        and s.seen_signatures
        and s.pair.excerpt_id == demo_doc.pages[0].excerpt_id
        and s.pair.quote in demo_doc.pages[0].text
        and child.pair.excerpt_id == demo_doc.pages[0].excerpt_id
        and child.pair.quote in demo_doc.pages[0].text
    )
    same_source = demo_match if (s.generated or child.generated) else (child.pair.quote == s.pair.quote)
    if (((s.generated or child.generated) and not demo_match)
            or child is s or not s.pair.scenario or not child.pair.scenario
            or child.pair.scenario == s.pair.scenario
            or not same_source or child.language != s.language
            or any(not x.finding or x.pair.concept != s.pair.concept
                   or x.finding.concept_id != s.pair.concept
                   or x.finding.source_id != s.pair.excerpt_id or x.pair.excerpt_id != s.pair.excerpt_id
                   for x in (s, child))):
        return pending("unavailable")

    before, after = attempt(s), attempt(child)
    concept = change(before.concept, after.concept)
    term = change(before.terminology, after.terminology)
    suggested = recommendation(s)["recommended"]
    override = None if not s.selected or suggested == "learner_choice" else s.selected != suggested
    journey = Journey(recommended=suggested, selected=s.selected, override=override, format=s.format,
                      completed=list(s.finished_lessons),
                      combinedCompleted=s.selected == "both" and {"concept", "term_only"} <= set(s.finished_lessons))
    comparison = Comparison(concept=concept, terminology=term, pattern=pattern(concept, term, after.outcome),
                            misconception=misconception(before, after))
    # Never attach a newer demo's metadata to an archived source.
    adapter = get_adapter(s.pair.concept)
    demo = adapter.document if adapter else None
    page = next((p for p in demo.pages if p.excerpt_id == s.pair.excerpt_id
                 and (p.text == s.pair.quote or (demo_match and s.pair.quote in p.text))), None) if demo else None
    return Complete(language=s.language, topic=s.pair.concept, sourceId=s.pair.excerpt_id,
                    sourceTitle=demo.title if page else None, sourcePage=page.page if page else None,
                    baseline=before, reassessment=after, comparison=comparison, journey=journey,
                    nextStep=NEXT[after.outcome])
