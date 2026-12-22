"""Fixed, stateless synthetic walkthrough backed only by MockProvider."""
from .models import Assessment
from .providers import MockProvider
from .service import assess
from .synthetic import OBSERVATIONS, PACKS


OFFLINE_DEMO_LABEL = "OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT"
BRIDGEBACK_APPLICATION = "Y to X because X has more sugar."
BRIDGEBACK_PROMPT = (
    "At equal pressure and temperature, jar X has 4% sugar and jar Y 2%. "
    "Only water crosses. Predict net flow and explain."
)


def build_offline_demo():
    observations = {
        **OBSERVATIONS,
        ("osmosis", "application", BRIDGEBACK_APPLICATION): ("correct", None),
    }
    provider = MockProvider(observations)
    reference = PACKS["osmosis"]
    attempts = (
        (
            "bridgecheck",
            Assessment(
                concept_id="osmosis",
                application="B to A because water goes to less sugar.",
                terminology="evaporation",
            ),
            reference.application_prompt,
        ),
        (
            "bridgeback",
            Assessment(
                concept_id="osmosis",
                application=BRIDGEBACK_APPLICATION,
                terminology="osmosis",
            ),
            BRIDGEBACK_PROMPT,
        ),
    )
    results = {}
    for stage, answers, prompt in attempts:
        results[stage] = {
            "prompt": prompt,
            "responses": {
                "application": answers.application,
                "terminology": answers.terminology,
            },
            "finding": assess(answers, reference, provider).model_dump(mode="json"),
        }
    return {
        "label": OFFLINE_DEMO_LABEL,
        "topic": "osmosis",
        "source": {
            "id": reference.source_id,
            "title": "Synthetic osmosis fixture",
            "page": 1,
            "quote": reference.excerpt,
        },
        **results,
        "intervention": {
            "choice": "both",
            "format": "story",
            "completed": ["concept", "term_only"],
        },
    }
