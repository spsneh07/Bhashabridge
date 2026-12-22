"""New transfer items for a separate synthetic check, never prompt exemplars."""
from pathlib import Path
import json
from app.questions import predefined, Gradient, Motion


def samples():
    return [json.loads(line) for line in Path(__file__).with_name(
        "independent.jsonl").read_text(encoding="utf8").splitlines()]


def transfer(concept):
    pair = predefined(concept)
    if concept == "osmosis":
        return pair.model_copy(update={
            "scenario": Gradient(concentrations={"L": 7, "R": 2}, water_passes=True,
                                 solute_passes=False, equal_pressure=True),
            "application": "At equal pressure and temperature, left L has 7% sugar and "
                           "right R has 2%. Only water crosses. Predict net direction and explain.",
            "expected_application": "R to L because L has a higher solute concentration."})
    return pair.model_copy(update={
        "scenario": Motion(a=1, b=0, c=0, seconds=5),
        "application": "For position x=t² metres, t in seconds, how fast and in which "
                       "direction is the object moving at t=5? Explain.",
        "expected_application": "Slope 2t evaluated at five is +10 m/s."})
