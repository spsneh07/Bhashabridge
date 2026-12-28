"""Phase 5F.7B: Unified deterministic construction for Physics and Chemistry."""
import pytest

from app import limiting_reactant, ohms_law
from app.adapters import build_supported_pair, get_adapter
from app.content import CANDIDATE_DEMOS, DEMOS
from app.materials import Document, Page
from app.questions import generate_fresh, supported_demo


class _ReviewOnlyAI:
    """Fake AI that rejects any SelectedPair LLM generation call."""
    model = "fake-review"

    def __init__(self):
        self.schemas = []
        self.calls = []
        self.trace = None

    def ask(self, task, data, schema):
        self.schemas.append(schema.__name__)
        if schema.__name__ == "SelectedPair":
            raise AssertionError("SelectedPair LLM generation must not run for deterministic demo")
        if schema.__name__ == "Review":
            return schema(grounded=True, independent=True, safe=True)
        raise AssertionError(f"Unexpected schema {schema.__name__}")


def _with_candidates(monkeypatch, *, physics=False, chemistry=False):
    monkeypatch.setenv("BRIDGE_ENV", "test")
    monkeypatch.setenv("BRIDGE_ENABLE_OHMS_LAW", "1" if physics else "0")
    monkeypatch.setenv("BRIDGE_ENABLE_LIMITING_REACTANT", "1" if chemistry else "0")


def test_supported_demo_respects_candidate_gates_and_uploads(monkeypatch):
    # Bio and Math always supported
    assert supported_demo(DEMOS["osmosis"], "osmosis") is True
    assert supported_demo(DEMOS["derivative"], "derivative") is True

    # Disabled candidates return False
    _with_candidates(monkeypatch, physics=False, chemistry=False)
    assert supported_demo(CANDIDATE_DEMOS["ohms_law"], "ohms_law") is False
    assert supported_demo(CANDIDATE_DEMOS["limiting_reactant"], "limiting_reactant") is False

    # Enabled candidates return True only for exact predefined docs
    _with_candidates(monkeypatch, physics=True, chemistry=True)
    assert supported_demo(CANDIDATE_DEMOS["ohms_law"], "ohms_law") is True
    assert supported_demo(CANDIDATE_DEMOS["limiting_reactant"], "limiting_reactant") is True

    # Uploaded/pasted doc with identical text or modified ID must return False
    uploaded = Document(
        id="uploaded:1", title="Custom", origin="pasted",
        pages=(Page(page=1, page_id="p1", excerpt_id="uploaded:1:abc",
                    text=CANDIDATE_DEMOS["ohms_law"].pages[0].text),),
    )
    assert supported_demo(uploaded, "ohms_law") is False
    assert supported_demo(uploaded, "osmosis") is False


@pytest.mark.parametrize("concept,pool_idx", [
    ("ohms_law", 0),   # current
    ("ohms_law", 8),   # voltage
    ("ohms_law", 12),  # resistance
    ("limiting_reactant", 0),  # first reactant limiting
    ("limiting_reactant", 1),  # second reactant limiting
    ("limiting_reactant", 2),  # exact tie
])
def test_build_supported_pair_all_six_candidate_configs(monkeypatch, concept, pool_idx):
    _with_candidates(monkeypatch, physics=True, chemistry=True)
    adapter = get_adapter(concept)
    assert adapter is not None
    if concept == "ohms_law":
        ohms_law._CIRCUIT_CURSOR = pool_idx
    else:
        limiting_reactant._REACTION_CURSOR = pool_idx
    scen = adapter.sample_scenario(set(), advance=True)
    ans = adapter.canonical_expected_application(scen)
    base_pair = build_supported_pair(adapter, scen, ans, transfer=False)
    xfer_pair = build_supported_pair(adapter, scen, ans, transfer=True)

    # Distinct baseline vs transfer stems; identical source provenance
    assert base_pair.terminology != xfer_pair.terminology
    assert base_pair.excerpt_id == adapter.document.pages[0].excerpt_id
    assert base_pair.quote == adapter.document.pages[0].text
    assert base_pair.term not in base_pair.application
    assert base_pair.scenario == scen
    # Deterministic MCQ placement contains base term + 2 unique distractors
    assert base_pair.term in base_pair.terminology
    assert "A)" in base_pair.terminology and "B)" in base_pair.terminology and "C)" in base_pair.terminology


@pytest.mark.parametrize("concept", ["ohms_law", "limiting_reactant"])
def test_generate_fresh_uses_deterministic_review_only_for_candidates(monkeypatch, concept):
    _with_candidates(monkeypatch, physics=True, chemistry=True)
    ai = _ReviewOnlyAI()
    pair = generate_fresh(CANDIDATE_DEMOS[concept], concept, 1, ai, transfer=False)
    assert ai.schemas == ["Review"]
    assert pair.concept == concept
    assert pair.excerpt_id == CANDIDATE_DEMOS[concept].pages[0].excerpt_id
