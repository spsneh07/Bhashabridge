"""Stage 2C Full Live Journey QA Runner (PREPARED ONLY — zero live calls without --execute).

Plans two full isolated in-memory learner journeys:
  1. Biology Hindi: baseline 2/0 (LIKELY_LANGUAGE_GAP) -> TermBridge -> fresh BridgeBack 2/2.
  2. Math Hinglish: baseline 0/0 (POSSIBLE_MIXED_GAP) -> combined support (steps + term_only) -> fresh BridgeBack 2/2.

Synthetic learner answers are derived dynamically from the ACTUAL generated typed scenario,
never from hardcoded numbers or labels.

Modes:
  python scripts/stage2c_journey_qa.py                 # Dry-run cost & gate plan (default)
  python scripts/stage2c_journey_qa.py --mock-verify   # Offline end-to-end verification (zero network)
  python scripts/stage2c_journey_qa.py --execute --max-http-attempts 42
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app import learning  # noqa: E402
from app.adapters import _display_side, _motion_metrics, get_adapter  # noqa: E402
from app.content import DEMOS  # noqa: E402
from app.insights import insights  # noqa: E402
from app.languages import localize  # noqa: E402
from app.questions import (  # noqa: E402
    Gradient,
    Motion,
    RUBRIC,
    Review,
    append_signature,
    generate_fresh,
    scenario_fingerprint,
    scenario_signature,
)
from app.workflow import Session, State, transition  # noqa: E402

COST_BREAKDOWN = {
    "journey_1_biology_hi": {
        "baseline_generation": {"expected": 4, "worst_case": 6},
        "baseline_evaluation": {"expected": 2, "worst_case": 4},
        "support_term_only": {"expected": 0, "worst_case": 0, "note": "deterministic template"},
        "bridgeback_generation": {"expected": 4, "worst_case": 6},
        "bridgeback_evaluation": {"expected": 2, "worst_case": 4},
        "total_expected": 12,
        "total_worst_case": 20,
    },
    "journey_2_math_hinglish": {
        "baseline_generation": {"expected": 4, "worst_case": 6},
        "baseline_evaluation": {"expected": 2, "worst_case": 4},
        "support_combined_steps_plus_term": {"expected": 1, "worst_case": 2, "note": "plan_for on steps"},
        "bridgeback_generation": {"expected": 4, "worst_case": 6},
        "bridgeback_evaluation": {"expected": 2, "worst_case": 4},
        "total_expected": 13,
        "total_worst_case": 22,
    },
    "combined_expected": 25,
    "combined_worst_case": 42,
    "recommended_hard_cap": 42,
}

EARLY_STOP_GATES = [
    "Stop immediately if total HTTP attempts reach --max-http-attempts (including internal retries)",
    "Stop on any scientific/math key mismatch or mutated scenario",
    "Stop on any invalid Unicode / control character / U+FFFD",
    "Stop if BridgeBack scenario matches baseline scenario",
    "Stop if baseline/BridgeBack outcomes or dimension scores diverge unexpectedly from synthetic target",
    "Stop if Insights state != complete or SourceTrace excerpt_id mismatches",
]


def derive_bio_hi_correct(scenario: Gradient) -> str:
    low, high = sorted(scenario.concentrations, key=scenario.concentrations.get)
    d_low, d_high = _display_side(low), _display_side(high)
    c_low, c_high = scenario.concentrations[low], scenario.concentrations[high]
    return f"पानी {d_low} ({c_low}%) से {d_high} ({c_high}%) की ओर जाएगा क्योंकि {d_high} में चीनी की सांद्रता अधिक है।"


def derive_math_hinglish_misconception(scenario: Motion) -> str:
    _, t, pos, _, _, _, _, _, _ = _motion_metrics(scenario)
    return f"Position hi velocity hai isliye {t} s par speed {pos} m/s hai."


def derive_math_hinglish_correct(scenario: Motion) -> str:
    _, t, _, vel, _, _, deriv_plain, _, _ = _motion_metrics(scenario)
    vel_sign = f"+{vel}" if vel > 0 else str(vel)
    return f"Derivative dx/dt = {deriv_plain} hai, {t} s par velocity {vel_sign} m/s hogi."


class HardCapExceeded(RuntimeError):
    pass


@dataclass
class HttpBudget:
    max_attempts: int
    used: int = 0
    events: list[dict] = field(default_factory=list)

    def consume(self, operation: str):
        if self.used >= self.max_attempts:
            raise HardCapExceeded(f"Hard HTTP-attempt cap reached ({self.max_attempts})")
        self.used += 1
        self.events.append({"attempt": self.used, "op": operation})


class MockJourneyAI:
    """Offline deterministic AI matching production schemas (zero network calls)."""

    model = "mock-gemini"

    def __init__(self, budget: HttpBudget, *, app_status: str, term_status: str, misconception: str | None = None):
        self.budget = budget
        self.app_status = app_status
        self.term_status = term_status
        self.misconception = misconception
        self.calls: list[dict] = []

    def ask(self, task, data, schema):
        name = schema.__name__
        self.budget.consume(name)
        self.calls.append({"provider": "mock", "model": self.model, "schema": name})

        if name == "SelectedPair":
            scen = data["required_scenario"]
            concept = data["concept"]
            page = DEMOS[concept].pages[0]
            if concept == "osmosis":
                low, high = sorted(scen["concentrations"], key=scen["concentrations"].get)
                c_low, c_high = scen["concentrations"][low], scen["concentrations"][high]
                return schema.model_validate(dict(
                    scenario=scen, concept="osmosis",
                    application=f"Given {low} ({c_low}% sugar) and {high} ({c_high}% sugar) at equal pressure, only water passes. Which way is net water flow and why?",
                    terminology="What describes net water movement across a selective membrane? A) evaporation B) osmosis C) filtration",
                    expected_application=f"Net water movement is from {low} to {high} because water moves toward higher sugar concentration.",
                    term="osmosis", variants=["osmosis"],
                    misconceptions={"reversed_gradient": "Water moves to lower sugar."},
                    rubric=RUBRIC, excerpt_id=page.excerpt_id, quote=page.text,
                ))
            a, b, c, t = scen["a"], scen["b"], scen["c"], scen["seconds"]
            a_str = "-t²" if a == -1 else ("t²" if a == 1 else f"{a}t²")
            b_str = "" if b == 0 else (" + t" if b == 1 else " - t" if b == -1 else (f" + {b}t" if b > 0 else f" - {abs(b)}t"))
            c_str = "" if c == 0 else (f" + {c}" if c > 0 else f" - {abs(c)}")
            vel = 2 * a * t + b
            return schema.model_validate(dict(
                scenario=scen, concept="derivative",
                application=f"Given x(t) = {a_str}{b_str}{c_str}, what is instantaneous velocity at {t} seconds and why?",
                terminology="What term describes instantaneous rate of change of position? A) integral B) derivative C) mean",
                expected_application=f"Derivative gives {vel} m/s at {t} s.",
                term="derivative", variants=["derivative"],
                misconceptions={"distance_as_speed": "Position equals velocity."},
                rubric=RUBRIC, excerpt_id=page.excerpt_id, quote=page.text,
            ))
        if name == "Review":
            return schema.model_validate({"grounded": True, "independent": True, "safe": True})
        if name == "Translation":
            protected = data["application"]
            if "Beaker" in protected or "Jar" in protected or "Chamber" in protected or "Flask" in protected or "Tank" in protected:
                # Preserve exact digits/labels from the source prompt in mock Hindi
                return schema.model_validate({"question": protected.replace("Which way is net water flow and why?", "पानी का शुद्ध बहाव किस दिशा में होगा और क्यों?")})
            return schema.model_validate({"question": protected.replace("what is instantaneous velocity at", "instantaneous velocity kya hogi at").replace("and why?", "aur kyun?")})
        if name == "Plan":
            return schema.model_validate({
                "source_id": data["source_id"],
                "focus": data["focus"],
                "setting": "lab",
                "emphasis": "contrast" if data.get("target_error") else "rule",
                "supported": True,
            })
        if name == "Semantics":
            scen = data["scenario"]
            if "concentrations" in scen:
                _, high = sorted(scen["concentrations"], key=scen["concentrations"].get)
                return schema.model_validate({
                    "source_key": "S1", "relevant": True, "supports_rule": True,
                    "student_answer_span": f"{_display_side(high)}",
                    "prediction": f"{high}", "prediction_correct": True,
                    "reasoning_present": True, "reasoning_quote": "चीनी की सांद्रता अधिक है",
                    "reasoning": "correct", "misconception": None,
                    "contradictory": False, "unsupported_guess": False,
                })
            a, b, c, t = scen["a"], scen["b"], scen["c"], scen["seconds"]
            pos = a * t * t + b * t + c
            vel = 2 * a * t + b
            if self.app_status == "correct":
                return schema.model_validate({
                    "source_key": "S1", "relevant": True, "supports_rule": True,
                    "student_answer_span": f"{'+' if vel > 0 else ''}{vel} m/s",
                    "prediction": str(vel), "prediction_correct": True,
                    "reasoning_present": True, "reasoning_quote": "Derivative dx/dt",
                    "reasoning": "correct", "misconception": None,
                    "contradictory": False, "unsupported_guess": False,
                })
            return schema.model_validate({
                "source_key": "S1", "relevant": True, "supports_rule": True,
                "student_answer_span": f"{pos} m/s",
                "prediction": str(pos), "prediction_correct": False,
                "reasoning_present": True, "reasoning_quote": "Position hi velocity hai",
                "reasoning": "wrong", "misconception": self.misconception,
                "contradictory": False, "unsupported_guess": False,
            })
        if name == "Recognition":
            return schema.model_validate({
                "source_key": "S1", "relevant": True, "supports_rule": True,
                "student_answer_span": data["answer"],
                "status": self.term_status,
            })
        raise AssertionError(f"Unexpected schema: {name}")


def run_mock_verification() -> dict:
    budget = HttpBudget(max_attempts=42)
    results = {}

    # --- Journey 1: Biology Hindi (2/0 -> TermBridge -> BridgeBack 2/2) ---
    b_ai = MockJourneyAI(budget, app_status="correct", term_status="incorrect")
    bio_pair = generate_fresh(DEMOS["osmosis"], "osmosis", 1, b_ai)
    bio_loc = localize(bio_pair, "hi", b_ai)
    s1 = Session(
        bio_loc, True, language="hi", generated=True,
        seen_signatures=[scenario_signature(bio_pair)],
        seen_scenarios=[scenario_fingerprint(bio_pair.scenario)],
    )
    transition(s1, "start")
    transition(s1, "application", derive_bio_hi_correct(bio_pair.scenario))
    transition(s1, "reveal")
    transition(s1, "terminology", "evaporation")
    # Evaluate with mock AI
    from app.workflow import evaluate as wf_evaluate
    wf_evaluate(s1, b_ai)
    transition(s1, "continue")
    assert s1.finding.concept.score == 2 and s1.finding.terminology.score == 0
    assert s1.finding.outcome.value == "LIKELY_LANGUAGE_GAP"
    learning.select(s1, "term_only")
    learning.teach(s1, "term_only")
    learning.finish(s1, "term_only")

    t1_ai = MockJourneyAI(budget, app_status="correct", term_status="correct")
    t1_pair = generate_fresh(
        DEMOS["osmosis"], "osmosis", 1, t1_ai,
        exclude_signatures=s1.seen_signatures, exclude_scenarios=s1.seen_scenarios,
    )
    t1_loc = localize(t1_pair, "hi", t1_ai)
    child1 = Session(
        t1_loc, True, language="hi", generated=True,
        seen_signatures=append_signature(s1.seen_signatures, scenario_signature(t1_pair)),
        seen_scenarios=append_signature(s1.seen_scenarios, scenario_fingerprint(t1_pair.scenario)),
    )
    transition(child1, "start")
    transition(child1, "application", derive_bio_hi_correct(t1_pair.scenario))
    transition(child1, "reveal")
    transition(child1, "terminology", "osmosis")
    wf_evaluate(child1, t1_ai)
    transition(child1, "continue")
    s1.transfer = child1
    ins1 = insights(s1)
    assert ins1.state == "complete"
    assert ins1.comparison.concept == "unchanged"
    assert ins1.comparison.terminology == "improved"
    assert ins1.comparison.pattern == "terminology_improved"
    assert child1.pair.scenario != s1.pair.scenario
    results["journey_1_biology_hi"] = {
        "status": "MOCK_PASS",
        "baseline": [s1.finding.concept.score, s1.finding.terminology.score, s1.finding.outcome.value],
        "reassessment": [child1.finding.concept.score, child1.finding.terminology.score, child1.finding.outcome.value],
        "pattern": ins1.comparison.pattern,
        "transfer_independent": True,
        "mock_calls_used": len(b_ai.calls) + len(t1_ai.calls),
    }

    # --- Journey 2: Math Hinglish (0/0 -> combined steps + term_only -> BridgeBack 2/2) ---
    m_ai = MockJourneyAI(budget, app_status="incorrect", term_status="incorrect", misconception="distance_as_speed")
    math_pair = generate_fresh(DEMOS["derivative"], "derivative", 1, m_ai)
    math_loc = localize(math_pair, "hinglish", m_ai)
    s2 = Session(
        math_loc, True, language="hinglish", generated=True,
        seen_signatures=[scenario_signature(math_pair)],
        seen_scenarios=[scenario_fingerprint(math_pair.scenario)],
    )
    transition(s2, "start")
    transition(s2, "application", derive_math_hinglish_misconception(math_pair.scenario))
    transition(s2, "reveal")
    transition(s2, "terminology", "integral")
    wf_evaluate(s2, m_ai)
    transition(s2, "continue")
    assert s2.finding.concept.score == 0 and s2.finding.terminology.score == 0
    assert s2.finding.outcome.value == "POSSIBLE_MIXED_GAP"
    learning.select(s2, "both", "steps")
    from app.teaching import lesson as build_lesson
    s2.lessons["steps"] = build_lesson(s2, "steps", m_ai)
    s2.active_lesson = "steps"
    learning.finish(s2, "steps")
    learning.teach(s2, "term_only")
    learning.finish(s2, "term_only")

    t2_ai = MockJourneyAI(budget, app_status="correct", term_status="correct")
    t2_pair = generate_fresh(
        DEMOS["derivative"], "derivative", 1, t2_ai,
        exclude_signatures=s2.seen_signatures, exclude_scenarios=s2.seen_scenarios,
    )
    t2_loc = localize(t2_pair, "hinglish", t2_ai)
    child2 = Session(
        t2_loc, True, language="hinglish", generated=True,
        seen_signatures=append_signature(s2.seen_signatures, scenario_signature(t2_pair)),
        seen_scenarios=append_signature(s2.seen_scenarios, scenario_fingerprint(t2_pair.scenario)),
    )
    transition(child2, "start")
    transition(child2, "application", derive_math_hinglish_correct(t2_pair.scenario))
    transition(child2, "reveal")
    transition(child2, "terminology", "derivative")
    wf_evaluate(child2, t2_ai)
    transition(child2, "continue")
    s2.transfer = child2
    ins2 = insights(s2)
    assert ins2.state == "complete"
    assert ins2.comparison.concept == "improved"
    assert ins2.comparison.terminology == "improved"
    assert ins2.comparison.pattern == "both_improved"
    assert child2.pair.scenario != s2.pair.scenario
    results["journey_2_math_hinglish"] = {
        "status": "MOCK_PASS",
        "baseline": [s2.finding.concept.score, s2.finding.terminology.score, s2.finding.outcome.value],
        "reassessment": [child2.finding.concept.score, child2.finding.terminology.score, child2.finding.outcome.value],
        "pattern": ins2.comparison.pattern,
        "transfer_independent": True,
        "mock_calls_used": len(m_ai.calls) + len(t2_ai.calls),
    }

    return {
        "mode": "MOCK_VERIFY (zero network calls)",
        "total_mock_calls": budget.used,
        "hard_cap": budget.max_attempts,
        "journeys": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 2C full live journey QA runner")
    parser.add_argument("--mock-verify", action="store_true", help="Run offline mock end-to-end verification")
    parser.add_argument("--max-http-attempts", type=int, default=42, help="Hard HTTP-attempt cap")
    args = parser.parse_args()

    if args.mock_verify:
        print(json.dumps(run_mock_verification(), indent=2, ensure_ascii=False))
        return 0

    print(json.dumps({
        "mode": "DRY_RUN (zero network calls — Stage 2C live execution requires explicit owner approval)",
        "cost_breakdown": COST_BREAKDOWN,
        "early_stop_gates": EARLY_STOP_GATES,
        "recovery_behavior": {
            "transient_503_429": "Retried cleanly within Gemini() allowance and counted in HttpBudget",
            "validation_or_semantic_rejection": "Fail-closed 422; no silent synthetic fallback; locked submissions preserved",
            "budget_exhaustion": "HardCapExceeded halts immediately before next outbound HTTP request",
        },
        "storage_isolation": "Local in-memory Memory() only; zero hosted Supabase writes",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
