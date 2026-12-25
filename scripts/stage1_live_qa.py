"""Stage 1 Live QA Runner (PREPARED ONLY — NEVER runs live calls without --execute).

Scope: 4 fresh question pairs (osmosis x 2, derivative x 2, English only).
Enforces:
- Hard HTTP-attempt cap across ALL calls including retries (default: 16).
- Independent first-principles academic verification BEFORE comparing stored keys.
- Early-stop gates on any scientific error, answer leak, placeholder stem, or >1 validation failure.
- Clear distinction between generation-only vs full-journey provider call costs.

Usage (dry-run, default — zero network calls):
    python scripts/stage1_live_qa.py

Usage (explicit owner-approved live execution):
    python scripts/stage1_live_qa.py --execute --max-http-attempts 16
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.content import DEMOS  # noqa: E402
from app.languages import localize  # noqa: E402
from app.materials import has_invalid_unicode  # noqa: E402
from app.questions import (  # noqa: E402
    Gradient,
    Motion,
    append_signature,
    generate_fresh,
    scenario_fingerprint,
    scenario_signature,
    validate_dynamic_structure,
)


STAGE1_PLAN = (
    ("osmosis", "en", 2),
    ("derivative", "en", 2),
)

STAGE2A_PLAN = (
    ("osmosis", "hi", 1),
    ("osmosis", "hinglish", 1),
    ("derivative", "hi", 1),
    ("derivative", "hinglish", 1),
)

STAGE2A_RESUME_PLAN = (
    ("osmosis", "hi", 1),
    ("derivative", "hi", 1),
    ("osmosis", "hinglish", 1),
)

STAGE2A_CLOSE_PLAN = (
    ("derivative", "hi", 1),
    ("derivative", "hinglish", 1),
)

STAGE2A_HINGLISH_PLAN = (
    ("derivative", "hinglish", 1),
)

COST_ESTIMATE = {
    "generation_only": {
        "pairs": 4,
        "expected_calls_per_pair": "2 (1 generate + 1 Review)",
        "worst_case_calls_per_pair": "4 (2 attempts x [generate + Review])",
        "total_expected_http_attempts": 8,
        "total_worst_case_http_attempts": 16,
    },
    "full_journey_en": {
        "pairs": 4,
        "baseline_generation_max": 4,
        "baseline_eval_max": "4 (2 axes x [extract + optional span repair])",
        "lesson_plan_max": "2 (1 plan + 1 schema repair)",
        "bridgeback_generation_max": 4,
        "bridgeback_eval_max": 4,
        "worst_case_per_learner_journey_en": 18,
        "worst_case_4_journeys_en": 72,
    },
    "full_journey_hi_or_hinglish": {
        "additional_localization_calls_per_generation": "2 (1 translate + 1 Review)",
        "worst_case_per_learner_journey_non_en": 22,
    },
}


class HardCapExceeded(RuntimeError):
    pass


@dataclass
class BoundedGemini:
    """Thin wrapper around app.live.Gemini enforcing a hard HTTP-attempt cap.

    Wraps BOTH ``ask()`` and ``inner.generate()`` so internal transient retries
    inside ``Gemini.generate()`` are counted and strictly capped.
    """

    inner: object
    max_attempts: int
    attempts: int = 0
    history: list[dict] = field(default_factory=list)

    def __post_init__(self):
        orig_generate = self.inner.generate
        orig_request = getattr(self.inner, "_request", None)

        def capped_generate(client, **kwargs):
            if client is not None:
                if self.attempts >= self.max_attempts:
                    raise HardCapExceeded(f"Hard HTTP-attempt cap reached ({self.max_attempts})")
                self.attempts += 1
            return orig_generate(client, **kwargs)

        async def capped_request(**kwargs):
            if self.attempts >= self.max_attempts:
                raise HardCapExceeded(f"Hard HTTP-attempt cap reached ({self.max_attempts})")
            self.attempts += 1
            return await orig_request(**kwargs)

        self.inner.generate = capped_generate
        if orig_request is not None:
            self.inner._request = capped_request

    @property
    def calls(self):
        return self.inner.calls

    @property
    def model(self):
        return self.inner.model

    def ask(self, task, data, schema):
        if self.attempts >= self.max_attempts:
            raise HardCapExceeded(f"Hard HTTP-attempt cap reached ({self.max_attempts})")
        before = self.attempts
        result = self.inner.ask(task, data, schema)
        call_meta = self.inner.calls[-1] if self.inner.calls else {}
        self.history.append({
            "http_attempts_delta": self.attempts - before,
            "total_in_pair": self.attempts,
            "schema": schema.__name__,
            "latency_ms": call_meta.get("latency_ms"),
            "tokens": call_meta.get("tokens"),
            "model": call_meta.get("model"),
        })
        return result


def _norm_label(text: str) -> str:
    return " ".join(text.replace("_", " ").casefold().split())


def verify_independently(pair) -> list[str]:
    """First-principles academic checks independent of Gemini Review."""
    errors: list[str] = []
    for field_name in ("application", "terminology", "expected_application", "term", "quote"):
        if has_invalid_unicode(getattr(pair, field_name)):
            errors.append(f"invalid_unicode:{field_name}")
    if errors:
        return errors
    try:
        validate_dynamic_structure(pair)
    except Exception as exc:
        errors.append(f"structure_validation_failed:{exc}")
        return errors

    if isinstance(pair.scenario, Gradient):
        g = pair.scenario
        if not g.water_passes or g.solute_passes or not g.equal_pressure:
            errors.append("osmosis_invalid_conditions")
        low, high = sorted(g.concentrations, key=g.concentrations.get)
        if g.prediction() != high:
            errors.append(f"osmosis_key_mismatch:expected={high},got={g.prediction()}")
        norm_expected = _norm_label(pair.expected_application)
        n_low, n_high = re.escape(_norm_label(low)), re.escape(_norm_label(high))
        forward = re.search(
            rf"(?<!\w)(?:{n_low}\s+(?:to|toward|towards|→|->)\s+{n_high}|(?:to|toward|towards)\s+{n_high})(?!\w)",
            norm_expected,
        )
        reversed_dir = re.search(
            rf"(?<!\w){n_high}\s+(?:to|toward|towards|→|->)\s+{n_low}(?!\w)",
            norm_expected,
        )
        if reversed_dir or not forward:
            errors.append("osmosis_expected_answer_missing_or_reversed_direction")
    elif isinstance(pair.scenario, Motion):
        m = pair.scenario
        vel = 2 * m.a * m.seconds + m.b
        if str(vel) != m.prediction():
            errors.append(f"motion_key_mismatch:expected={vel},got={m.prediction()}")
        if not re.search(rf"(?<![\w.])[+]?{re.escape(str(vel))}\b", pair.expected_application.replace("−", "-")):
            errors.append("motion_expected_answer_missing_velocity")
    else:
        errors.append("missing_typed_scenario")

    if "..." in pair.terminology or "…" in pair.terminology:
        errors.append("terminology_ellipsis_placeholder")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 1 / 2A BhashaBridge live QA runner")
    parser.add_argument("--execute", action="store_true", help="Actually invoke live Gemini API")
    parser.add_argument("--stage", choices=("1", "2a", "2a-resume", "2a-close", "2a-hinglish"), default="1", help="Plan stage to execute")
    parser.add_argument("--max-http-attempts", type=int, default=16, help="Hard HTTP-attempt cap")
    parser.add_argument("--only-concept", choices=("osmosis", "derivative"), default=None,
                        help="Execute only one concept from the selected plan")
    parser.add_argument("--count", type=int, default=None,
                        help="Override pair count per selected concept")
    args = parser.parse_args()

    base_plan = (
        STAGE2A_HINGLISH_PLAN if args.stage == "2a-hinglish"
        else STAGE2A_CLOSE_PLAN if args.stage == "2a-close"
        else STAGE2A_RESUME_PLAN if args.stage == "2a-resume"
        else STAGE2A_PLAN if args.stage == "2a"
        else STAGE1_PLAN
    )
    plan = tuple(
        (c, lang, args.count if args.count is not None else n)
        for c, lang, n in base_plan
        if args.only_concept is None or c == args.only_concept
    )

    if not args.execute:
        print(json.dumps({
            "mode": "DRY_RUN (zero network calls)",
            "plan": plan,
            "hard_http_attempt_cap": args.max_http_attempts,
            "cost_estimate": COST_ESTIMATE,
            "early_stop_gates": [
                "Stop immediately on any independent scientific/math key error",
                "Stop immediately on any answer or target-term leak",
                "Stop immediately on any placeholder/truncated terminology stem",
                "Stop if >1 validation failure occurs across the 4 pairs",
                "Stop when total HTTP attempts reach --max-http-attempts",
            ],
        }, indent=2))
        return 0

    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        print("ERROR: GEMINI_API_KEY or GOOGLE_API_KEY required for --execute", file=sys.stderr)
        return 2

    from app.live import Gemini  # local import so dry-run never touches SDK

    total_attempts = 0
    validation_failures = 0
    seen_sigs: list[str] = []
    seen_scens: list[str] = []
    report: list[dict] = []

    for concept, language, count in plan:
        doc = DEMOS[concept]
        for idx in range(count):
            remaining = args.max_http_attempts - total_attempts
            if remaining <= 0:
                print("EARLY STOP: hard HTTP-attempt cap reached", file=sys.stderr)
                return 3
            bounded = BoundedGemini(Gemini(), max_attempts=remaining)
            try:
                pair = generate_fresh(
                    doc, concept, 1, bounded,
                    exclude_signatures=seen_sigs,
                    exclude_scenarios=seen_scens,
                )
                localized = localize(pair, language, bounded) if language != "en" else pair
            except Exception as exc:
                total_attempts += bounded.attempts
                validation_failures += 1
                report.append({
                    "concept": concept,
                    "idx": idx + 1,
                    "language": language,
                    "http_attempts": bounded.attempts,
                    "calls": bounded.history,
                    "model": bounded.model,
                    "error_type": type(exc).__name__,
                    "error": getattr(exc, "detail", str(exc)),
                })
                if isinstance(exc, HardCapExceeded) or bounded.attempts >= remaining:
                    print("EARLY STOP: hard HTTP-attempt cap reached", file=sys.stderr)
                    print(json.dumps({"total_attempts": total_attempts, "report": report}, indent=2, ensure_ascii=False))
                    return 3
                if validation_failures > 1:
                    print("EARLY STOP: >1 validation failure", file=sys.stderr)
                    print(json.dumps({"total_attempts": total_attempts, "report": report}, indent=2, ensure_ascii=False))
                    return 4
                continue
            total_attempts += bounded.attempts
            seen_sigs = append_signature(seen_sigs, scenario_signature(pair))
            seen_scens = append_signature(seen_scens, scenario_fingerprint(pair.scenario))
            issues = verify_independently(pair)
            if language != "en" and has_invalid_unicode(localized.application):
                issues.append("invalid_unicode:localized_application")
            if language != "en" and localized.terminology != pair.terminology:
                issues.append("terminology_changed_during_localization")
            report.append({
                "concept": concept,
                "idx": idx + 1,
                "language": language,
                "http_attempts": bounded.attempts,
                "calls": bounded.history,
                "model": bounded.model,
                "issues": issues,
                "scenario": pair.scenario.model_dump() if pair.scenario else None,
                "original_application": pair.application,
                "application": localized.application,
                "terminology": localized.terminology,
                "expected_application": pair.expected_application,
                "term": pair.term,
                "variants": pair.variants,
                "misconceptions": pair.misconceptions,
                "excerpt_id": pair.excerpt_id,
                "quote": pair.quote,
            })
            if issues:
                print("EARLY STOP: independent academic check failed", file=sys.stderr)
                print(json.dumps({"total_attempts": total_attempts, "report": report}, indent=2, ensure_ascii=False))
                return 5

    print(json.dumps({
        "status": f"STAGE_{args.stage.upper()}_PASS_PENDING_EDUCATOR_REVIEW",
        "total_attempts": total_attempts,
        "pairs_verified": len(report),
        "report": report,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
