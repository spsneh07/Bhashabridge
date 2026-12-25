"""QA-only offline mock API server for full Chromium Stage 2C mock journeys.

Uses the REAL production FastAPI routes, state machine, adapters, validators,
canonical keys, localization checks, and Memory() store with a deterministic
mock Gemini provider. Zero network calls, zero credentials, zero hosted writes.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from qa_guard import require_local_qa, safe_environment

if not safe_environment():
    raise RuntimeError("QA requires local development or test with in-memory storage")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

import app.learning as learning  # noqa: E402
import app.routes as routes  # noqa: E402
import app.workflow as workflow  # noqa: E402
from fastapi import Request  # noqa: E402
from app.main import app  # noqa: E402

_CALLS = 0


class OfflineMockGemini:
    model = "offline-mock-gemini"

    def __init__(self):
        self.calls: list[dict] = []

    def ask(self, task, data, schema):
        global _CALLS
        _CALLS += 1
        name = schema.__name__
        self.calls.append({"provider": "offline-mock", "model": self.model, "schema": name})
        if name == "SelectedPair":
            scen = data["required_scenario"]
            concept = data["concept"]
            page = data["source"]
            if concept == "limiting_reactant":
                from app.limiting_reactant import _make_reaction, _reaction_canonical_expected, _reaction_canonical_prompt
                r = _make_reaction(
                    scen["equation"], scen["reactant_a"], scen["reactant_b"],
                    scen["coeff_a"], scen["coeff_b"], scen["moles_a"], scen["moles_b"],
                    scen["reaction_label"],
                )
                return schema.model_validate(dict(
                    scenario=scen, concept="limiting_reactant",
                    application=_reaction_canonical_prompt(r),
                    terminology="Which term describes the reactant that is completely consumed first and limits product formed? A) excess reactant B) limiting reactant C) catalyst",
                    expected_application=_reaction_canonical_expected(r) or "",
                    term="limiting reactant", variants=["limiting reactant", "limiting reagent"],
                    misconceptions={
                        "smaller_moles_only": "Chose the reactant with fewer raw moles without dividing by stoichiometric coefficient.",
                        "larger_amount_excess_only": "Chose the reactant with more moles as the limiting reactant.",
                    },
                    rubric="Application and terminology scored independently.",
                    excerpt_id=page["excerpt_id"], quote=page["text"],
                ))
            if concept == "ohms_law":
                from app.ohms_law import _ohm_canonical_expected, _ohm_canonical_prompt, _make_circuit
                c = _make_circuit(scen["voltage_v"], scen["resistance_ohm"], scen["unknown"], scen["circuit_label"])
                return schema.model_validate(dict(
                    scenario=scen, concept="ohms_law",
                    application=_ohm_canonical_prompt(c),
                    terminology="Which law states that at constant temperature, current through an ohmic resistor is directly proportional to voltage? A) Hooke's law B) Ohm's law C) Conservation of energy",
                    expected_application=_ohm_canonical_expected(c) or "",
                    term="Ohm's law", variants=["Ohm's law", "Ohms law", "ohm's law"],
                    misconceptions={
                        "multiplied_vr": "Multiplied voltage by resistance instead of dividing.",
                        "inverted_ratio": "Divided resistance by voltage instead of voltage by resistance.",
                    },
                    rubric="Application and terminology scored independently.",
                    excerpt_id=page["excerpt_id"], quote=page["text"],
                ))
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
                    rubric="Application and terminology scored independently.",
                    excerpt_id=page["excerpt_id"], quote=page["text"],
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
                misconceptions={"confuse_position_with_velocity": "Using position value directly as velocity."},
                rubric="Application and terminology scored independently.",
                excerpt_id=page["excerpt_id"], quote=page["text"],
            ))
        if name == "Review":
            return schema.model_validate({"grounded": True, "independent": True, "safe": True})
        if name == "Translation":
            protected = data["application"]
            if "balanced equation" in protected.lower() or "limiting" in protected.lower():
                if "Which reactant is limiting" in protected:
                    hi = (
                        protected.replace(
                            "Which reactant is limiting (or is it an exact stoichiometric tie), and why?",
                            "कौन-सा अभिकारक सीमांत है (या यह सटीक बराबर अनुपात है), और क्यों?",
                        )
                        .replace("consider the balanced equation", "संतुलित समीकरण")
                        .replace("You start with", "आपके पास")
                        .replace("mol of", "mol")
                        .replace("and", "और")
                        .replace("In ", "")
                    )
                    return schema.model_validate({"question": hi})
                hinglish = (
                    protected.replace("consider the balanced equation", "balanced equation dekhein:")
                    .replace("You start with", "Aapke paas")
                    .replace("Which reactant is limiting (or is it an exact stoichiometric tie), and why?", "Kaunsa reactant limiting hai (ya exact tie hai), aur kyun?")
                )
                return schema.model_validate({"question": hinglish})
            if "resistor" in protected.lower() or "ohmic" in protected.lower():
                if "What is the signed current" in protected:
                    hi = (
                        protected.replace("In ", "")
                        .replace("source is connected across a", "स्रोत एक")
                        .replace("resistor at constant temperature. What is the signed current through the resistor, and why?", "प्रतिरोधक से स्थिर तापमान पर जुड़ा है। प्रतिरोधक में दिशा सहित धारा (A) कितनी होगी और क्यों?")
                    )
                    return schema.model_validate({"question": hi})
                hinglish = (
                    protected.replace("source drives a current of", "source se current")
                    .replace("through an ohmic resistor at constant temperature. What is its resistance in ohms, and why?", "ohmic resistor mein constant temperature par flow hoti hai. Iska resistance ohms mein kitna hoga aur kyun?")
                )
                return schema.model_validate({"question": hinglish})
            if "water" in protected.lower() or "sugar" in protected.lower():
                hi = (
                    protected.replace(
                        ". Temperature and pressure are equal on both sides. Only water can cross. In which direction will water move overall, and why?",
                        " को अलग करती है। दोनों तरफ़ तापमान और दबाव समान हैं। केवल पानी पार जा सकता है। कुल मिलाकर पानी किस दिशा में जाएगा और क्यों?",
                    )
                    .replace(
                        ". Temperature and pressure are equal on both sides. Only water can cross. Which way is the net flow of water and why?",
                        " को अलग करती है। दोनों तरफ़ तापमान और दबाव समान हैं। केवल पानी पार जा सकता है। पानी का शुद्ध बहाव किस दिशा में होगा और क्यों?",
                    )
                    .replace("A membrane separates", "एक झिल्ली")
                    .replace("sugar", "चीनी")
                    .replace("and", "और")
                )
                return schema.model_validate({"question": hi})
            hinglish = (
                protected.replace("A cart moves along a line. Its position in metres is", "Ek cart line ke along move karti hai. Iski position metres mein")
                .replace("A robot travels along a track. Its position in metres is", "Ek robot track ke along travel karta hai. Iski position metres mein")
                .replace(", with t in seconds.", " hai, jahan t seconds mein hai.")
                .replace("What is its instantaneous velocity at", "Iski instantaneous velocity")
                .replace("what velocity should its sensor show at that instant, and why?", "sensor ko us instant par kaunsi velocity dikhani chahiye, aur kyun?")
                .replace("and why?", "par kya hogi aur kyun?")
            )
            return schema.model_validate({"question": hinglish})
        if name == "Plan":
            return schema.model_validate({
                "source_id": data["source_id"], "focus": data["focus"],
                "setting": "lab", "emphasis": "contrast" if data.get("target_error") else "rule",
                "supported": True,
            })
        if name == "Semantics":
            scen = data["scenario"]
            ans = data["answer"]
            if "reactant_a" in scen:
                import re as _re
                from app.limiting_reactant import _make_reaction, _TIE_TOKENS_RE
                r = _make_reaction(
                    scen["equation"], scen["reactant_a"], scen["reactant_b"],
                    scen["coeff_a"], scen["coeff_b"], scen["moles_a"], scen["moles_b"],
                    scen["reaction_label"],
                )
                expected = r.prediction()
                if _TIE_TOKENS_RE.search(ans):
                    pred = "tie"
                    span_match = _TIE_TOKENS_RE.search(ans)
                    span = span_match.group(0) if span_match else "tie"
                else:
                    found = next((sp for sp in (r.reactant_a, r.reactant_b) if _re.search(rf"(?<!\w){_re.escape(sp)}(?!\w)", ans, _re.I)), None)
                    pred = found or ans[:10]
                    span = found or ans[:10]
                ok = pred.casefold() == (expected or "").casefold()
                reason_q = (
                    "अनुपात बराबर" if "अनुपात बराबर" in ans
                    else "अनुपात छोटा" if "अनुपात छोटा" in ans
                    else "कम मोल देखकर" if "कम मोल देखकर" in ans
                    else "ratio barabar" if "ratio barabar" in ans
                    else "ratio chhota" if "ratio chhota" in ans
                    else "Sirf moles dekhne" if "Sirf moles dekhne" in ans
                    else "equal ratio" if "equal ratio" in ans
                    else "smaller ratio" if "smaller ratio" in ans
                    else "fewer raw moles"
                )
                return schema.model_validate({
                    "source_key": "S1", "relevant": True, "supports_rule": True,
                    "student_answer_span": span,
                    "prediction": pred, "prediction_correct": ok,
                    "reasoning_present": True, "reasoning_quote": reason_q,
                    "reasoning": "correct" if ok else "wrong",
                    "misconception": None if ok else "smaller_moles_only",
                    "contradictory": False, "unsupported_guess": False,
                })
            if "resistance_ohm" in scen:
                from fractions import Fraction
                from app.ohms_law import _make_circuit, _OHM_VALUE_RE, _parse_ohm_value, _unit_for
                c = _make_circuit(scen["voltage_v"], scen["resistance_ohm"], scen["unknown"], scen["circuit_label"])
                expected_val = Fraction(c.prediction() or "0")
                expected_unit = _unit_for(c.unknown)
                match = _OHM_VALUE_RE.search(ans)
                span = match[0] if match else ans[:20]
                val, unit = _parse_ohm_value(span)
                ok = val == expected_val and unit == expected_unit
                reason_q = "स्थिर तापमान" if "स्थिर तापमान" in ans else ("गलती से गुणा" if "गलती से गुणा" in ans else ("Constant temperature" if "Constant temperature" in ans else ("Multiply karne se" if "Multiply karne se" in ans else "Ohm's law")))
                return schema.model_validate({
                    "source_key": "S1", "relevant": True, "supports_rule": True,
                    "student_answer_span": span,
                    "prediction": span, "prediction_correct": ok,
                    "reasoning_present": True, "reasoning_quote": reason_q,
                    "reasoning": "correct" if ok else "wrong",
                    "misconception": None if ok else "multiplied_vr",
                    "contradictory": False, "unsupported_guess": False,
                })
            if "concentrations" in scen:
                _, high = sorted(scen["concentrations"], key=scen["concentrations"].get)
                return schema.model_validate({
                    "source_key": "S1", "relevant": True, "supports_rule": True,
                    "student_answer_span": high,
                    "prediction": high, "prediction_correct": True,
                    "reasoning_present": True, "reasoning_quote": "अधिक चीनी की सांद्रता",
                    "reasoning": "correct", "misconception": None,
                    "contradictory": False, "unsupported_guess": False,
                })
            a, b, c, t = scen["a"], scen["b"], scen["c"], scen["seconds"]
            pos = a * t * t + b * t + c
            vel = 2 * a * t + b
            if "Position hi velocity" in ans:
                return schema.model_validate({
                    "source_key": "S1", "relevant": True, "supports_rule": True,
                    "student_answer_span": f"{pos} m/s",
                    "prediction": str(pos), "prediction_correct": False,
                    "reasoning_present": True, "reasoning_quote": "Position hi velocity hai",
                    "reasoning": "wrong", "misconception": "confuse_position_with_velocity",
                    "contradictory": False, "unsupported_guess": False,
                })
            return schema.model_validate({
                "source_key": "S1", "relevant": True, "supports_rule": True,
                "student_answer_span": f"{'+' if vel > 0 else ''}{vel} m/s",
                "prediction": str(vel), "prediction_correct": True,
                "reasoning_present": True, "reasoning_quote": "Derivative dx/dt",
                "reasoning": "correct", "misconception": None,
                "contradictory": False, "unsupported_guess": False,
            })
        if name == "Recognition":
            term = data["answer"].strip().lower()
            correct = term in ("osmosis", "derivative", "ohm's law", "ohms law", "limiting reactant", "limiting reagent")
            return schema.model_validate({
                "source_key": "S1", "relevant": True, "supports_rule": True,
                "student_answer_span": data["answer"],
                "status": "correct" if correct else "incorrect",
            })
        raise AssertionError(f"Unexpected schema: {name}")


# Patch Gemini reference on routes, workflow and learning (QA-only, zero network calls)
os.environ.setdefault("GEMINI_API_KEY", "offline-mock-key-no-network")
routes.Gemini = OfflineMockGemini
workflow.Gemini = OfflineMockGemini
learning.Gemini = OfflineMockGemini


@app.get("/_qa/http-count")
def qa_http_count(request: Request):
    require_local_qa(request)
    return {"count": _CALLS, "cap": 42, "events": []}


@app.get("/_qa/latest-scenario")
def qa_latest_scenario(request: Request):
    require_local_qa(request)
    with routes.store.lock:
        sessions = [v for (k, _), (_, v) in routes.store.records.items() if k == "session"]
    if not sessions:
        return {"available": False}
    latest = sessions[-1]
    active = latest.transfer or latest
    return {
        "available": True,
        "concept": active.pair.concept,
        "scenario": active.pair.scenario.model_dump() if active.pair.scenario else None,
        "is_transfer": latest.transfer is not None,
    }


@app.post("/_qa/set-circuit-index")
def qa_set_circuit_index(request: Request, index: int = 0):
    """QA-only loopback endpoint to select a specific Ohm's law unknown for deterministic mock runs."""
    require_local_qa(request)
    import app.ohms_law as ohms_law
    ohms_law._CIRCUIT_CURSOR = index % len(ohms_law._CIRCUIT_POOL)
    return {"cursor": ohms_law._CIRCUIT_CURSOR}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", proxy_headers=False, port=18001, log_level="warning")
