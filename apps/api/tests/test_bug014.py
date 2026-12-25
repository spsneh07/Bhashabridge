"""BUG-014 regressions: math protection during translation, safe quantity checks & diagnostics."""
import logging

import pytest

from app.content import DEMOS
from app.languages import _protect_math, _restore_math, localize
from app.materials import Problem
from app.questions import Motion, Pair, Review, RUBRIC

_OK_REVIEW = Review(grounded=True, independent=True, safe=True)


class ScriptedTranslator:
    def __init__(self, translated, review=_OK_REVIEW):
        self.translated = translated
        self.review = review
        self.calls = []
        self.prompts = []
        self.model = "mock-gemini"

    def ask(self, task, data, schema):
        self.prompts.append((task, data, schema.__name__))
        self.calls.append({"provider": "mock", "model": self.model})
        if schema.__name__ == "Review":
            return schema.model_validate(self.review.model_dump())
        return schema.model_validate({"question": self.translated})


def _math_pair(app_text=None):
    page = DEMOS["derivative"].pages[0]
    quote = page.text[: page.text.index("Position graph")].strip()
    return Pair(
        scenario=Motion(a=1, b=2, c=1, seconds=4),
        concept="derivative",
        application=app_text
        or "An object moves along a line such that its position in metres is given by x(t) = 1t² + 2t + 1. What is the instantaneous velocity at 4 seconds and why?",
        terminology="What is the term for the slope of the tangent to a position-time graph? A) integral B) derivative C) mean",
        expected_application="For x = t² + 2t + 1, dx/dt = 2t + 2 gives +10 m/s at 4 s.",
        term="derivative",
        variants=["derivative"],
        misconceptions={"average": "Dividing position by elapsed time."},
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=quote,
    )


def test_math_expression_protected_and_restored_verbatim():
    pair = _math_pair()
    protected, placeholders = _protect_math(pair.application)
    assert "__MATH_A__" in protected
    assert "x(t) = 1t² + 2t + 1" not in protected
    assert placeholders["__MATH_A__"] == "x(t) = 1t² + 2t + 1"
    assert _restore_math(protected, placeholders) == pair.application

    # Reordered Hinglish translation preserves exact equation verbatim (even 1t²) and passes!
    ai = ScriptedTranslator(
        "__MATH_B__ par us object ki instantaneous velocity kya hogi aur kyun, agar position __MATH_A__ metres di hai?"
    )
    localized = localize(pair, "hinglish", ai)
    assert "x(t) = 1t² + 2t + 1" in localized.application
    assert "4 seconds" in localized.application
    assert "__MATH_" not in localized.application
    assert "x(t) = 1t² + 2t + 1" in ai.prompts[1][1]["translated"]


def test_missing_or_duplicated_math_placeholder_rejected(caplog):
    pair = _math_pair()
    ai_missing = ScriptedTranslator("4 seconds par velocity kya hogi aur kyun?")
    with caplog.at_level(logging.WARNING), pytest.raises(Problem) as exc:
        localize(pair, "hinglish", ai_missing)
    assert exc.value.status == 422
    assert "reason=missing_math_placeholder" in caplog.text

    caplog.clear()
    ai_dup = ScriptedTranslator("__MATH_A__ aur __MATH_A__ ke liye 4 seconds par velocity kya hai?")
    with caplog.at_level(logging.WARNING), pytest.raises(Problem) as exc:
        localize(pair, "hinglish", ai_dup)
    assert exc.value.status == 422
    assert "reason=missing_math_placeholder" in caplog.text


def test_genuine_numerical_change_rejected_with_sanitized_reason(caplog):
    pair = _math_pair()
    ai = ScriptedTranslator("__MATH_B__ par 5 extra velocity kya hogi aur kyun, agar position __MATH_A__ metres di hai?")
    with caplog.at_level(logging.WARNING), pytest.raises(Problem) as exc:
        localize(pair, "hinglish", ai)
    assert exc.value.status == 422
    assert "reason=changed_quantities" in caplog.text


def test_unicode_corruption_and_term_leak_rejected_with_diagnostics(caplog):
    pair = _math_pair()
    ai_bad_unicode = ScriptedTranslator("__MATH_B__ par velocity\x10 kya hogi, __MATH_A__?")
    with caplog.at_level(logging.WARNING), pytest.raises(Problem):
        localize(pair, "hinglish", ai_bad_unicode)
    assert "reason=invalid_unicode" in caplog.text

    caplog.clear()
    ai_leak = ScriptedTranslator("__MATH_B__ par derivative kya hoga, __MATH_A__?")
    with caplog.at_level(logging.WARNING), pytest.raises(Problem):
        localize(pair, "hinglish", ai_leak)
    assert "reason=term_leak" in caplog.text
