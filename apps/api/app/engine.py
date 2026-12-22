from .models import ConceptScore, TermScore, Thresholds, Outcome

ROUTES = {
    (True, True): (Outcome.UNDERSTANDING_DEMONSTRATED, "extension"),
    (True, False): (Outcome.LIKELY_LANGUAGE_GAP, "term_only"),
    (False, True): (Outcome.POSSIBLE_CONCEPT_GAP, "concept"),
    (False, False): (Outcome.POSSIBLE_MIXED_GAP, "both"),
}


def band(score, low, minimum):
    if score is None or low < score < minimum:
        return None
    return score >= minimum


def classify(concept: ConceptScore, terminology: TermScore,
             policy: Thresholds = Thresholds()):
    applied = band(concept.score, policy.concept_low, policy.concept_min)
    recognized = band(terminology.score, policy.term_low, policy.term_min)
    if applied is None or recognized is None:
        question = ("What happens in this example, and why?" if applied is None
                    else "Which English term fits this example?")
        return Outcome.INCONCLUSIVE, "clarify", question
    return *ROUTES[applied, recognized], None
