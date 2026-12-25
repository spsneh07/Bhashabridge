"""QA-only offline mock API server for full Chromium Stage 2C mock journeys.

Uses the REAL production FastAPI routes, state machine, adapters, validators,
canonical keys, localization checks, and Memory() store with a deterministic
mock Gemini provider. Zero network calls, zero credentials, zero hosted writes.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

import app.learning as learning  # noqa: E402
import app.routes as routes  # noqa: E402
import app.workflow as workflow  # noqa: E402
from fastapi import Request  # noqa: E402
from app.main import app  # noqa: E402
from app.materials import Problem  # noqa: E402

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
            correct = term in ("osmosis", "derivative")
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
def qa_http_count():
    return {"count": _CALLS, "cap": 42, "events": []}


@app.get("/_qa/latest-scenario")
def qa_latest_scenario(request: Request):
    env = os.getenv("BRIDGE_ENV", "development").strip().lower()
    if env not in ("development", "test"):
        raise Problem(404, "Not found")
    if (request.client.host if request.client else "") not in ("127.0.0.1", "::1"):
        raise Problem(403, "Loopback only")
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=18001, log_level="warning")
