"""BUG-013 regressions: Motion raw-key unit handling, strict errors & fresh-session diversity."""
import pytest

from app.adapters import get_adapter
from app.content import DEMOS
from app.materials import Problem
from app.questions import Motion, Review, RUBRIC, _fresh_task, generate_fresh, validate_dynamic_structure

_OK_REVIEW = Review(grounded=True, independent=True, safe=True)


class DynamicMathAI:
    def __init__(self, expected_builder, review=_OK_REVIEW):
        self.expected_builder = expected_builder
        self.review = review
        self.calls = []
        self.prompts = []
        self.model = "mock-gemini"

    def ask(self, task, data, schema):
        self.prompts.append((task, data, schema.__name__))
        self.calls.append({"provider": "mock", "model": self.model})
        if schema.__name__ == "Review":
            return schema.model_validate(self.review.model_dump())
        s = data["required_scenario"]
        a, b, c, t = s["a"], s["b"], s["c"], s["seconds"]
        vel = 2 * a * t + b
        a_str = "-t²" if a == -1 else ("t²" if a == 1 else f"{a}t²")
        b_str = "" if b == 0 else (" + t" if b == 1 else " - t" if b == -1 else (f" + {b}t" if b > 0 else f" - {abs(b)}t"))
        c_str = "" if c == 0 else (f" + {c}" if c > 0 else f" - {abs(c)}")
        page = DEMOS["derivative"].pages[0]
        quote = page.text[: page.text.index("Position graph")].strip()
        return schema.model_validate(dict(
            scenario=s,
            concept="derivative",
            application=f"Given x(t) = {a_str}{b_str}{c_str}, what is instantaneous velocity at {t} seconds and why?",
            terminology="What term describes instantaneous rate of change of position? A) integral B) derivative C) mean",
            expected_application=self.expected_builder(vel, t),
            term="derivative",
            variants=["derivative"],
            misconceptions={"average": "Dividing position by elapsed time."},
            rubric=RUBRIC,
            excerpt_id=page.excerpt_id,
            quote=quote,
        ))


def test_fresh_task_explicitly_requests_velocity_units():
    assert "m/s" in _fresh_task()


def test_missing_units_canonicalized_safely_in_generate_fresh_but_strict_standalone():
    ai = DynamicMathAI(lambda vel, t: f"Derivative gives {vel} at {t} s.")
    pair = generate_fresh(DEMOS["derivative"], "derivative", 1, ai)
    assert "m/s" in pair.expected_application
    assert "m/s" in ai.prompts[1][1]["candidate"]["expected_application"]

    # Standalone validate_dynamic_structure stays strict by default
    no_unit_pair = pair.model_copy(update={"expected_application": f"Derivative gives {pair.scenario.prediction()}."})
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(no_unit_pair)
    assert "missing velocity units" in exc.value.detail.lower()


@pytest.mark.parametrize("bad_unit", ["km/h", "mph", "m/s²", "m/s^2", "cm/s"])
def test_incorrect_velocity_units_still_rejected(bad_unit):
    ai = DynamicMathAI(lambda vel, t: f"Derivative gives {vel} {bad_unit} at {t} s.")
    with pytest.raises(Problem) as exc:
        generate_fresh(DEMOS["derivative"], "derivative", 1, ai)
    assert exc.value.status == 422
    assert "incorrect velocity units" in exc.value.detail.lower()


def test_wrong_velocity_still_rejected():
    ai = DynamicMathAI(lambda vel, t: f"Derivative gives {vel + 7} m/s at {t} s.")
    with pytest.raises(Problem) as exc:
        generate_fresh(DEMOS["derivative"], "derivative", 1, ai)
    assert exc.value.status == 422
    assert "calculated velocity" in exc.value.detail.lower()


def test_negative_velocity_without_raw_units_canonicalizes_correctly(monkeypatch):
    import app.adapters as _adapters
    monkeypatch.setattr(_adapters, "_MOTION_TUPLES", ((-1, 2, 0, 4),))
    monkeypatch.setattr(_adapters, "_MOTION_CURSOR", 0)
    ai = DynamicMathAI(lambda vel, t: f"Slope at {t} s gives {vel}".replace("-", "−"))
    pair = generate_fresh(DEMOS["derivative"], "derivative", 1, ai)
    assert int(pair.scenario.prediction()) == -6
    assert "-6 m/s" in pair.expected_application


def test_fresh_session_diversity_without_manual_exclusion_history():
    for concept in ("osmosis", "derivative"):
        ad = get_adapter(concept)
        s1 = ad.sample_scenario((), advance=True)
        s2 = ad.sample_scenario((), advance=True)
        s3 = ad.sample_scenario((), advance=True)
        assert len({s1.model_dump_json(), s2.model_dump_json(), s3.model_dump_json()}) == 3
