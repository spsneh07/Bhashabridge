from itertools import product

import pytest
from pydantic import ValidationError

from app.engine import classify
from app.models import ConceptScore, TermScore, Thresholds


@pytest.mark.parametrize("c,t", list(product([None, 0, 1, 2], repeat=2)))
def test_all_score_pairs(c, t):
    label, action, question = classify(ConceptScore(score=c), TermScore(score=t))
    if c in (None, 1) or t in (None, 1):
        assert (label, action) == ("INCONCLUSIVE", "clarify")
        assert ("English term" in question) == (c in (0, 2))
        return
    assert question is None
    if c == 2:
        assert (label, action) == (("UNDERSTANDING_DEMONSTRATED", "extension")
                                   if t == 2 else ("LIKELY_LANGUAGE_GAP", "term_only"))
    elif t == 2:
        assert (label, action) == ("POSSIBLE_CONCEPT_GAP", "concept")
    else:
        assert (label, action) == ("POSSIBLE_MIXED_GAP", "both")


def test_configuration_is_independent():
    c, t = ConceptScore(score=1), TermScore(score=1)
    assert classify(c, t, Thresholds(concept_min=1))[0] == "INCONCLUSIVE"
    assert classify(c, t, Thresholds(concept_min=1, term_low=1))[0] == "LIKELY_LANGUAGE_GAP"
    assert classify(c, t, Thresholds(concept_low=1, term_min=1))[0] == "POSSIBLE_CONCEPT_GAP"


@pytest.mark.parametrize("config", [{"concept_min": 0}, {"term_low": 2},
                                    {"term_min": 3}, {"concept_low": -1}])
def test_invalid_policy(config):
    with pytest.raises(ValidationError):
        Thresholds(**config)


@pytest.mark.parametrize("value", [-1, 3, True, "1", 1.5])
def test_strict_scores(value):
    for model in (ConceptScore, TermScore):
        with pytest.raises(ValidationError):
            model(score=value)
