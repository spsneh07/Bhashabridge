"""Tests for typed ConceptAdapter registry and migrated concept logic."""
import pytest

from app.adapters import (
    ADAPTERS,
    PLANNED_CONCEPTS,
    adapter_for_scenario,
    get_adapter,
    list_active_concepts,
)
from app.content import DEMOS
from app.diagrams import Membrane, Tangent, draw
from app.models import Application, Evidence, Observation
from app.questions import Gradient, Motion, check, predefined
from app.semantic import passage


def test_active_adapters_registered_with_typed_contracts():
    assert set(list_active_concepts()) == {"osmosis", "derivative"}
    osmosis = get_adapter("osmosis")
    derivative = get_adapter("derivative")
    assert osmosis is not None and osmosis.subject == "biology"
    assert derivative is not None and derivative.subject == "mathematics"
    assert osmosis.document == DEMOS["osmosis"]
    assert derivative.document == DEMOS["derivative"]
    assert osmosis.diagram_kind == "membrane"
    assert derivative.diagram_kind == "tangent"
    assert get_adapter("unknown_concept") is None


def test_planned_extension_points_for_phase_5d_subjects():
    assert set(PLANNED_CONCEPTS) == {
        "ohms_law",
        "limiting_reactant",
        "binary_search",
        "price_elasticity",
    }
    assert {p.subject for p in PLANNED_CONCEPTS.values()} == {
        "physics",
        "chemistry",
        "computer_science",
        "economics",
    }
    for key, planned in PLANNED_CONCEPTS.items():
        assert planned.status == "planned"
        assert key not in ADAPTERS
        assert planned.concept_id == key
        assert len(planned.core_misconceptions) >= 2


@pytest.mark.parametrize("concept", ["osmosis", "derivative"])
def test_predefined_pair_and_validation_via_adapter(concept):
    adapter = get_adapter(concept)
    pair = predefined(concept)
    assert pair == adapter.build_predefined_pair()
    assert adapter_for_scenario(pair.scenario) is adapter
    check(pair, adapter.document.pages[0], concept)


def test_adapter_for_scenario_unknown_returns_none():
    assert adapter_for_scenario(None) is None
    assert adapter_for_scenario({"other": 1}) is None


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
@pytest.mark.parametrize("concept", ["osmosis", "derivative"])
def test_adapter_diagrams_and_transfer_pairs(concept, language):
    adapter = get_adapter(concept)
    pair = predefined(concept)
    spec = adapter.build_diagram(pair.scenario)
    assert isinstance(spec, Membrane if concept == "osmosis" else Tangent)
    rendered = draw(spec, language)
    assert rendered["svg"].startswith("<svg") and rendered["alt"]

    transfer = adapter.build_transfer_pair(pair, language)
    assert transfer.scenario != pair.scenario
    assert transfer.concept == concept
    assert transfer.excerpt_id == pair.excerpt_id
    assert transfer.quote == pair.quote
    assert transfer.scenario.prediction() is not None


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
def test_adapter_clarification_and_passage(language):
    for concept in ("osmosis", "derivative"):
        adapter = get_adapter(concept)
        pair = predefined(concept)
        ev = Evidence(
            application=Application(status="ambiguous", quote="?", source_id=pair.excerpt_id, misconception=None),
            terminology=Observation(status="ambiguous", quote="?", source_id=pair.excerpt_id),
            source_quote=pair.quote,
        )
        assert adapter.clarification_terminology(language, ev)
        assert adapter.clarification_application(language, "ambiguous")
        assert adapter.clarification_application(language, "contradictory")
        assert passage(pair, True) == adapter.passage_excerpt(pair.quote, True)
        assert passage(pair, False) == adapter.passage_excerpt(pair.quote, False)
        if language != "en":
            assert adapter.localized_application(language)
