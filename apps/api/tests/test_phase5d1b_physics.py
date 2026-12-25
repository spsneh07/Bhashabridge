"""Phase 5D.1B offline integration & 16×3 audit tests for Physics (Ohm's law)."""
from __future__ import annotations

from fractions import Fraction
import pytest
from fastapi.testclient import TestClient

from app.adapters import adapter_for_scenario, get_adapter, ohms_law_enabled
from app.diagrams import CircuitDiagram, draw
from app.main import app
from app.ohms_law import (
    _CIRCUIT_POOL,
    _circuit_fp,
    _make_circuit,
    _ohm_canonical_expected,
    _ohm_canonical_prompt,
    _ohm_leak,
    _ohm_scientific_key,
    build_ohms_law_adapter,
)
from app.workflow import Session, State

_GW = {"x-bridge-gateway": "test-gw-token"}


def test_activation_gate_fails_closed_in_staging_and_production(monkeypatch):
    monkeypatch.delenv("BRIDGE_ENABLE_OHMS_LAW", raising=False)
    monkeypatch.setenv("BRIDGE_ENV", "development")
    assert ohms_law_enabled() is False
    assert get_adapter("ohms_law") is None

    monkeypatch.setenv("BRIDGE_ENABLE_OHMS_LAW", "1")
    monkeypatch.setenv("BRIDGE_ENV", "staging")
    assert ohms_law_enabled() is False
    assert get_adapter("ohms_law") is None

    monkeypatch.setenv("BRIDGE_ENV", "production")
    assert ohms_law_enabled() is False
    assert get_adapter("ohms_law") is None

    monkeypatch.setenv("BRIDGE_ENV", "development")
    monkeypatch.setenv("RENDER", "true")
    assert ohms_law_enabled() is False
    monkeypatch.delenv("RENDER", raising=False)

    monkeypatch.setenv("BRIDGE_ENV", "test")
    assert ohms_law_enabled() is True
    assert get_adapter("ohms_law") is not None


def test_demo_endpoint_respects_activation_gate(monkeypatch):
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "test-gw-token")
    client = TestClient(app)

    monkeypatch.setenv("BRIDGE_ENV", "test")
    monkeypatch.delenv("BRIDGE_ENABLE_OHMS_LAW", raising=False)
    assert client.post("/v2/materials/demo/ohms_law", headers=_GW).status_code == 422

    monkeypatch.setenv("BRIDGE_ENABLE_OHMS_LAW", "1")
    res = client.post("/v2/materials/demo/ohms_law", headers=_GW)
    assert res.status_code == 200
    assert res.json()["title"] == "Ohm's law"

    # Legacy Biology & Math remain intact.
    assert client.post("/v2/materials/demo/osmosis", headers=_GW).status_code == 200
    assert client.post("/v2/materials/demo/derivative", headers=_GW).status_code == 200


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
@pytest.mark.parametrize("v,r,unknown,label", _CIRCUIT_POOL)
def test_audit_all_16_circuits_times_3_languages(monkeypatch, v, r, unknown, label, language):
    monkeypatch.setenv("BRIDGE_ENV", "test")
    monkeypatch.setenv("BRIDGE_ENABLE_OHMS_LAW", "1")
    adapter = build_ohms_law_adapter()
    scen = _make_circuit(v, r, unknown, label)

    # Scientific correctness & signed prediction
    pred = scen.prediction()
    assert pred is not None
    if unknown == "current":
        assert Fraction(pred) == Fraction(v, r)
    elif unknown == "voltage":
        assert Fraction(pred) == Fraction(v)
    else:
        assert Fraction(pred) == Fraction(r)

    # Canonical prompt never leaks the requested unknown
    prompt = _ohm_canonical_prompt(scen)
    assert label in prompt
    assert _ohm_leak(prompt, scen) is False

    # Canonical expected answer contains the exact signed value & unit
    key = _ohm_canonical_expected(scen)
    assert key is not None and pred in key

    # Diagram hides the requested unknown with '?'
    diag = adapter.build_diagram(scen)
    assert isinstance(diag, CircuitDiagram)
    svg = draw(diag, language)["svg"]
    assert "?" in svg
    if unknown == "current":
        assert "I = ?" in svg
    elif unknown == "voltage":
        assert f">{v} V<" not in svg
    else:
        assert f">{r} Ω<" not in svg

    # All 3 PersonaClass formats render cleanly in EN/HI/Hinglish
    for mode in ("story", "visual", "steps"):
        blocks, _ = adapter.build_lesson_blocks(mode, language, "In a lab", scen)
        assert len(blocks) >= 2


def test_persisted_physics_session_roundtrip_and_transfer(monkeypatch):
    monkeypatch.setenv("BRIDGE_ENV", "test")
    monkeypatch.setenv("BRIDGE_ENABLE_OHMS_LAW", "1")
    adapter = get_adapter("ohms_law")
    assert adapter is not None
    pair = adapter.build_predefined_pair()
    assert adapter_for_scenario(pair.scenario).concept_id == "ohms_law"

    s = Session(pair, False, language="en")
    s.state = State.APPLICATION_PENDING
    dumped = s.pair.model_dump_json()
    reloaded = type(pair).model_validate_json(dumped)
    assert reloaded.scenario == pair.scenario
    assert reloaded.scenario.prediction() == "3"

    transfer = adapter.build_transfer_pair(pair, "en")
    assert _ohm_scientific_key(transfer.scenario) != _ohm_scientific_key(pair.scenario)
    assert _circuit_fp(transfer.scenario) != _circuit_fp(pair.scenario)
