"""Phase 5D.2B offline integration & 48/48 independent audit tests for Chemistry."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.adapters import adapter_for_scenario, get_adapter, limiting_reactant_enabled
from app.diagrams import StoichiometryDiagram, draw
from app.limiting_reactant import (
    _REACTION_POOL,
    _make_reaction,
    _reaction_canonical_expected,
    _reaction_canonical_prompt,
    _reaction_fp,
    _reaction_leak,
    _reaction_scientific_key,
    build_limiting_reactant_adapter,
    is_balanced_equation,
)
from app.main import app
from app.workflow import Session, State

_GW = {"x-bridge-gateway": "test-gw-token"}

# Independently hand-derived scientific ground truth (NOT computed by adapter/scenario).
# Matches _REACTION_POOL order: (label, expected_limiting)
_INDEPENDENT_ANSWERS: dict[str, str] = {
    "Reaction A": "H2",   # 3/2 = 1.5 < 2/1 = 2
    "Reaction B": "O2",   # 2/1 = 2 < 5/2 = 2.5
    "Reaction C": "tie",  # 4/2 = 2 == 2/1 = 2
    "Reaction D": "H2",   # 4.5/3 = 1.5 < 2/1 = 2
    "Reaction E": "N2",   # 1/1 = 1 < 5/3 ≈ 1.67
    "Reaction F": "tie",  # 2/1 = 2 == 6/3 = 2
    "Reaction G": "Na",   # 3/2 = 1.5 < 3/1 = 3
    "Reaction H": "Cl2",  # 2.5/1 = 2.5 < 7/2 = 3.5
    "Reaction J": "O2",   # 5/2 = 2.5 < 3/1 = 3
    "Reaction K": "CH4",  # 1.5/1 = 1.5 < 4/2 = 2
    "Reaction L": "CO",   # 7/2 = 3.5 < 4/1 = 4
    "Reaction M": "tie",  # 6/2 = 3 == 3/1 = 3
    "Reaction N": "Mg",   # 3/2 = 1.5 < 2.5/1 = 2.5
    "Reaction P": "Fe",   # 5/4 = 1.25 < 4.5/3 = 1.5
    "Reaction Q": "O2",   # 4.5/3 = 1.5 < 8/4 = 2
    "Reaction R": "SO2",  # 2.5/2 = 1.25 < 2/1 = 2
}


def test_chemistry_flag_isolation_and_production_rejection(monkeypatch):
    monkeypatch.delenv("BRIDGE_ENABLE_LIMITING_REACTANT", raising=False)
    monkeypatch.setenv("BRIDGE_ENV", "development")
    assert limiting_reactant_enabled() is False
    assert get_adapter("limiting_reactant") is None

    monkeypatch.setenv("BRIDGE_ENABLE_LIMITING_REACTANT", "1")
    monkeypatch.setenv("BRIDGE_ENV", "staging")
    assert limiting_reactant_enabled() is False
    assert get_adapter("limiting_reactant") is None

    monkeypatch.setenv("BRIDGE_ENV", "production")
    assert limiting_reactant_enabled() is False
    assert get_adapter("limiting_reactant") is None

    monkeypatch.setenv("BRIDGE_ENV", "development")
    monkeypatch.setenv("RENDER", "true")
    assert limiting_reactant_enabled() is False
    monkeypatch.delenv("RENDER", raising=False)

    monkeypatch.setenv("BRIDGE_ENV", "test")
    assert limiting_reactant_enabled() is True
    assert get_adapter("limiting_reactant") is not None


def test_chemistry_demo_endpoint_gate_and_legacy_compatibility(monkeypatch):
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "test-gw-token")
    client = TestClient(app)

    monkeypatch.setenv("BRIDGE_ENV", "test")
    monkeypatch.delenv("BRIDGE_ENABLE_LIMITING_REACTANT", raising=False)
    assert client.post("/v2/materials/demo/limiting_reactant", headers=_GW).status_code == 422

    monkeypatch.setenv("BRIDGE_ENABLE_LIMITING_REACTANT", "1")
    res = client.post("/v2/materials/demo/limiting_reactant", headers=_GW)
    assert res.status_code == 200
    assert res.json()["title"] == "Limiting reactant"

    # Legacy Biology & Math remain intact regardless of Chemistry flag.
    assert client.post("/v2/materials/demo/osmosis", headers=_GW).status_code == 200
    assert client.post("/v2/materials/demo/derivative", headers=_GW).status_code == 200


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
@pytest.mark.parametrize("row", _REACTION_POOL)
def test_audit_all_16_reactions_times_3_languages_independent(monkeypatch, row, language):
    monkeypatch.setenv("BRIDGE_ENV", "test")
    monkeypatch.setenv("BRIDGE_ENABLE_LIMITING_REACTANT", "1")
    adapter = build_limiting_reactant_adapter()
    rxn = _make_reaction(*row)
    expected = _INDEPENDENT_ANSWERS[rxn.reaction_label]

    assert is_balanced_equation(rxn.equation) is True
    assert rxn.prediction() == expected

    # Prompt never leaks the limiting reactant or tie
    prompt = _reaction_canonical_prompt(rxn)
    assert rxn.equation in prompt
    assert _reaction_leak(prompt, rxn) is False

    # Canonical expected answer agrees with independent truth table
    key = _reaction_canonical_expected(rxn)
    assert key is not None
    if expected == "tie":
        assert "exact stoichiometric tie" in key.lower()
    else:
        assert f"{expected} is the limiting reactant" in key

    # Diagram hides limiting reactant with '?'
    diag = adapter.build_diagram(rxn)
    assert isinstance(diag, StoichiometryDiagram)
    svg = draw(diag, language)["svg"]
    assert svg.startswith("<svg")
    assert "Limiting reactant: ?" in svg or "सीमांत अभिकारक: ?" in svg

    # All 3 PersonaClass modes render cleanly in EN/HI/Hinglish
    for mode in ("story", "visual", "steps"):
        blocks, _ = adapter.build_lesson_blocks(mode, language, "In a lab", rxn)
        assert len(blocks) >= 2


def test_persisted_chemistry_session_roundtrip_and_independent_transfer(monkeypatch):
    monkeypatch.setenv("BRIDGE_ENV", "test")
    monkeypatch.setenv("BRIDGE_ENABLE_LIMITING_REACTANT", "1")
    adapter = get_adapter("limiting_reactant")
    assert adapter is not None
    pair = adapter.build_predefined_pair()
    assert adapter_for_scenario(pair.scenario).concept_id == "limiting_reactant"

    s = Session(pair, False, language="en")
    s.state = State.APPLICATION_PENDING
    reloaded = type(pair).model_validate_json(s.pair.model_dump_json())
    assert reloaded.scenario == pair.scenario
    assert reloaded.scenario.prediction() == "H2"

    transfer = adapter.build_transfer_pair(pair, "en")
    assert _reaction_scientific_key(transfer.scenario) != _reaction_scientific_key(pair.scenario)
    assert _reaction_fp(transfer.scenario) != _reaction_fp(pair.scenario)
