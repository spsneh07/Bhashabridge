from pydantic import ValidationError

from .engine import classify
from .models import (Assessment, ConceptScore, Evidence, Finding, Reference,
                     TermScore, Thresholds)
from .providers import Provider

POINTS = {"correct": 2, "partial": 1, "incorrect": 0}


class MissingSource(Exception):
    pass


class InvalidEvidence(Exception):
    pass


def assess(answers: Assessment, reference: Reference, provider: Provider,
           policy: Thresholds = Thresholds()) -> Finding:
    if (answers.concept_id != reference.concept_id or not reference.source_id.strip()
            or not reference.excerpt.strip()):
        raise MissingSource
    try:
        raw = provider.extract(answers, reference)
        if not isinstance(raw, str):
            raise InvalidEvidence
        evidence = Evidence.model_validate_json(raw)
    except (ValidationError, TimeoutError) as exc:
        raise InvalidEvidence from exc

    if evidence.source_quote != reference.excerpt:
        raise InvalidEvidence

    for axis in ("application", "terminology"):
        item = getattr(evidence, axis)
        original = getattr(answers, axis)
        if item.source_id != reference.source_id:
            raise InvalidEvidence
        if not original.strip():
            if item.status != "missing" or item.quote is not None:
                raise InvalidEvidence
        elif (item.status == "missing" or not item.quote or not item.quote.strip()
              or item.quote not in original):
            raise InvalidEvidence

    application = evidence.application
    error = application.misconception
    if application.status == "incorrect":
        if error not in reference.error_ids:
            raise InvalidEvidence
    elif error is not None:
        raise InvalidEvidence

    concept = ConceptScore(score=POINTS.get(application.status), misconception=error)
    term = TermScore(score=POINTS.get(evidence.terminology.status))
    outcome, intervention, question = classify(concept, term, policy)
    return Finding(concept_id=answers.concept_id, concept=concept, terminology=term,
                   outcome=outcome, intervention=intervention, clarification=question,
                   source_id=reference.source_id, policy=policy, provider=provider.name)
