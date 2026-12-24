"""Offline regression tests for Stage 1 independent verifier and snake_case labels."""
import sys
from pathlib import Path

from app.adapters import get_adapter
from app.content import DEMOS
from app.diagrams import Membrane, draw
from app.questions import Gradient, Pair, RUBRIC

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from stage1_live_qa import verify_independently  # noqa: E402


def _make_bio_pair(c1_label, c1_val, c2_label, c2_val, expected_text):
    page = DEMOS["osmosis"].pages[0]
    quote = page.text[page.text.index("Consider two"):page.text.index("Sugar cannot")].strip()
    return Pair(
        scenario=Gradient(
            concentrations={c1_label: c1_val, c2_label: c2_val},
            water_passes=True,
            solute_passes=False,
            equal_pressure=True,
        ),
        concept="osmosis",
        application=(
            f"Suppose {c1_label.replace('_', ' ')} has {c1_val}% sugar and "
            f"{c2_label.replace('_', ' ')} has {c2_val}% sugar at equal pressure. "
            "Only water passes. Which direction will net water movement occur and why?"
        ),
        terminology=(
            "What term describes the net movement of water from a more dilute solution "
            "to a more concentrated solution across a selectively permeable membrane? "
            "A) evaporation B) osmosis C) filtration"
        ),
        expected_application=expected_text,
        term="osmosis",
        variants=["osmosis"],
        misconceptions={"reverse_gradient": "Believing water moves toward the less sugary side."},
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=quote,
    )


def test_saved_stage1_biology_pairs_pass_offline():
    pair1 = _make_bio_pair(
        "left", 2, "right", 8,
        "Net water movement will occur from left to right because water moves from the more dilute solution to the more concentrated sugar solution.",
    )
    pair2 = _make_bio_pair(
        "solution_alpha", 3, "solution_beta", 12,
        "Net water movement will be from solution alpha to solution beta because water flows from the more dilute solution toward the more concentrated sugar solution.",
    )
    assert verify_independently(pair1) == []
    assert verify_independently(pair2) == []


def test_reversed_or_missing_direction_still_fails():
    reversed_pair = _make_bio_pair(
        "solution_alpha", 3, "solution_beta", 12,
        "Net water movement will be from solution beta to solution alpha because sugar is lower there.",
    )
    missing_pair = _make_bio_pair(
        "solution_alpha", 3, "solution_beta", 12,
        "Water molecules move across both sides of the membrane randomly.",
    )
    rev_issues = verify_independently(reversed_pair)
    miss_issues = verify_independently(missing_pair)
    assert rev_issues and any(
        "direction" in i for i in rev_issues
    )
    assert miss_issues and any(
        "direction" in i for i in miss_issues
    )


def test_snake_case_labels_display_cleanly_without_changing_canonical_keys():
    g = Gradient(
        concentrations={"solution_alpha": 3, "solution_beta": 12},
        water_passes=True,
        solute_passes=False,
        equal_pressure=True,
    )
    mem = Membrane(scenario=g, destination="solution_beta")
    rendered = draw(mem, "en")
    assert "solution alpha · 3% sugar" in rendered["svg"]
    assert "solution beta · 12% sugar" in rendered["svg"]
    assert "solution_alpha" not in rendered["svg"]
    assert "solution_beta" not in rendered["svg"]
    assert 'font-size="12"' in rendered["svg"]
    assert rendered["spec"]["scenario"]["concentrations"] == {"solution_alpha": 3, "solution_beta": 12}

    adapter = get_adapter("osmosis")
    blocks, _ = adapter.build_lesson_blocks("steps", "en", "In a lab", g)
    joined = " ".join(b[0] for b in blocks)
    assert "solution alpha" in joined and "solution beta" in joined
    assert "solution_alpha" not in joined and "solution_beta" not in joined
    assert "solution alpha" in adapter.reflection_prompt("en", g)
