"""Original synthetic material. Never use as a published course source."""
from .models import Reference

PACKS = {
    "osmosis": Reference(
        concept_id="osmosis", source_id="synthetic:water",
        excerpt="Osmosis is net water movement through a water-permeable membrane "
                "toward higher impermeant solute concentration at equal pressure.",
        application_prompt="At equal pressure a membrane passes water only. A has "
                           "1% sugar and B 5%. Which way is net water flow and why?",
        terminology_prompt="Which term names the net movement of water across a "
                           "selectively permeable membrane due to a solute gradient: "
                           "osmosis, evaporation or condensation?",
        error_ids=("reversed_gradient",)),
    "derivative": Reference(
        concept_id="derivative", source_id="synthetic:rate",
        excerpt="The derivative is instantaneous rate of change. For distance t² "
                "in metres at time t in seconds, the rate is 2t metres per second.",
        application_prompt="Distance is t² metres. Find the instantaneous speed at "
                           "3 seconds and explain your calculation.",
        terminology_prompt="Which means instantaneous rate of change: derivative, integral or mean?",
        error_ids=("distance_as_speed",)),
}

OBSERVATIONS = {
    ("osmosis", "application", text): ("correct", None)
    for text in (
        "Water moves from A to B because B has more sugar.",
        "पानी A से B जाएगा क्योंकि B में चीनी अधिक है।",
        "A se B paani jayega kyunki B mein sugar zyada hai.",
        "water go A to B cuz B has mor suger",
    )
}
OBSERVATIONS.update({
    ("osmosis", "application", "B to A because water goes to less sugar."):
        ("incorrect", "reversed_gradient"),
    ("osmosis", "application", "A to B"): ("partial", None),
    ("osmosis", "application", "A to B and also net B to A"): ("contradictory", None),
    ("osmosis", "application", "Osmosis is water movement through a membrane."):
        ("definition_only", None),
    ("osmosis", "terminology", "osmosis"): ("correct", None),
    ("osmosis", "terminology", "osmozis"): ("correct", None),
    ("osmosis", "terminology", "evaporation"): ("incorrect", None),
    ("osmosis", "terminology", "a diffusion process"): ("partial", None),
    ("derivative", "application", "2t at 3 gives 6 m/s"): ("correct", None),
    ("derivative", "application", "t² hai toh speed 9 m/s"):
        ("incorrect", "distance_as_speed"),
    ("derivative", "terminology", "derivative"): ("correct", None),
    ("derivative", "terminology", "integral"): ("incorrect", None),
})
