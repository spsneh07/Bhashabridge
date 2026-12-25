"""BUG-015 regressions: entity/quantity placeholder protection & label-quantity association."""
import logging

import pytest

from app.content import DEMOS
from app.languages import _protect_entities, _quantity_counts, localize
from app.materials import Problem
from app.questions import Gradient, Motion, Pair, Review, RUBRIC

_OK_REVIEW = Review(grounded=True, independent=True, safe=True)


class EchoTranslator:
    def __init__(self, template, review=_OK_REVIEW):
        self.template = template
        self.review = review
        self.calls = []
        self.prompts = []
        self.model = "mock-gemini"

    def ask(self, task, data, schema):
        self.prompts.append((task, data, schema.__name__))
        self.calls.append({"provider": "mock", "model": self.model})
        if schema.__name__ == "Review":
            return schema.model_validate(self.review.model_dump())
        text = self.template(data["application"]) if callable(self.template) else self.template
        return schema.model_validate({"question": text})


def _bio_pair(l1="Beaker P", c1=2, l2="Beaker Q", c2=9):
    page = DEMOS["osmosis"].pages[0]
    quote = page.text[page.text.index("Consider two"):page.text.index("Sugar cannot")].strip()
    return Pair(
        scenario=Gradient(concentrations={l1: c1, l2: c2}, water_passes=True, solute_passes=False, equal_pressure=True),
        concept="osmosis",
        application=f"Given {l1} containing {c1}% sugar and {l2} containing {c2}% sugar at equal pressure, only water crosses. Which way is net water flow and why?",
        terminology="What describes net water movement across a selective membrane? A) evaporation B) osmosis C) filtration",
        expected_application=f"Net water movement is from {l1} ({c1}% sugar) to {l2} ({c2}% sugar).",
        term="osmosis",
        variants=["osmosis"],
        misconceptions={"reversed_gradient": "Water moves to lower sugar."},
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=quote,
    )


def test_protect_entities_masks_gradient_labels_and_percentages():
    pair = _bio_pair("Beaker P", 2, "Beaker Q", 9)
    protected, placeholders = _protect_entities(pair.application, pair)
    assert "Beaker P" not in protected and "Beaker Q" not in protected
    assert "2%" not in protected and "9%" not in protected
    assert set(placeholders.values()) == {"Beaker P", "Beaker Q", "2%", "9%"}


def test_reordered_hindi_preserves_entities_and_quantities_verbatim():
    pair = _bio_pair("Beaker P", 2, "Beaker Q", 9)
    _, ph = _protect_entities(pair.application, pair)
    rev = {v: k for k, v in ph.items()}
    template = f"{rev['9%']} चीनी वाले {rev['Beaker Q']} और {rev['2%']} चीनी वाले {rev['Beaker P']} में समान दबाव पर शुद्ध जल प्रवाह किस ओर होगा और क्यों?"
    ai = EchoTranslator(template)
    localized = localize(pair, "hi", ai)
    assert "Beaker P" in localized.application and "Beaker Q" in localized.application
    assert "2%" in localized.application and "9%" in localized.application
    assert "__MATH_" not in localized.application


def test_percentage_spacing_and_devanagari_digit_normalization():
    assert _quantity_counts("2 % और 9 प्रतिशत") == _quantity_counts("2% and 9%")
    assert _quantity_counts("२% और ९%") == _quantity_counts("2% and 9%")


def test_swapped_label_quantity_association_rejected(caplog):
    pair = _bio_pair("Beaker P", 2, "Beaker Q", 9)
    _, ph = _protect_entities(pair.application, pair)
    rev = {v: k for k, v in ph.items()}
    # Swap 2% and 9% next to Beaker P and Beaker Q (same multiset, wrong scientific pairing!)
    swapped = f"{rev['Beaker P']} में {rev['9%']} चीनी है और {rev['Beaker Q']} में {rev['2%']} चीनी है, शुद्ध प्रवाह किस ओर होगा?"
    ai = EchoTranslator(swapped)
    with caplog.at_level(logging.WARNING), pytest.raises(Problem) as exc:
        localize(pair, "hi", ai)
    assert exc.value.status == 422
    assert "reason=swapped_label_quantity" in caplog.text


def test_unknown_placeholder_rejected(caplog):
    pair = _bio_pair("Beaker P", 2, "Beaker Q", 9)
    ai = EchoTranslator("__MATH_A__ __MATH_B__ __MATH_C__ __MATH_D__ __MATH_Z__?")
    with caplog.at_level(logging.WARNING), pytest.raises(Problem) as exc:
        localize(pair, "hi", ai)
    assert exc.value.status == 422
    assert "reason=missing_math_placeholder" in caplog.text
