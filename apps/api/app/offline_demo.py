"""Fixed, stateless synthetic walkthrough backed only by MockProvider.

Supports 4 subjects x 3 languages without touching production adapters,
capability gates, Gemini providers, or database storage.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .content import CANDIDATE_DEMOS, DEMOS
from .insights import (
    Attempt,
    Comparison,
    Complete,
    Evidence,
    Journey,
    NEXT,
    change as insight_change,
    misconception as insight_misconception,
    pattern as insight_pattern,
)
from .models import Assessment, Outcome, Reference
from .providers import MockProvider
from .service import assess
from .synthetic import OBSERVATIONS, PACKS

OFFLINE_DEMO_LABEL = "OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT"
CANDIDATE_STATUS_LABEL = "Offline accepted · Not production-approved"

Topic = Literal["osmosis", "derivative", "ohms_law", "limiting_reactant"]
DemoLang = Literal["en", "hi", "hinglish"]

TOPICS: tuple[Topic, ...] = ("osmosis", "derivative", "ohms_law", "limiting_reactant")
LANGUAGES: tuple[DemoLang, ...] = ("en", "hi", "hinglish")

# Backward-compatible constants referenced by existing documentation/tests.
BRIDGEBACK_APPLICATION = "Y to X because X has more sugar."
BRIDGEBACK_PROMPT = (
    "At equal pressure and temperature, jar X has 4% sugar and jar Y 2%. "
    "Only water crosses. Predict net flow and explain."
)


class InvalidOfflineDemoQuery(ValueError):
    """Raised when topic or lang query parameters are outside the allowlist."""


@dataclass(frozen=True)
class AttemptFixture:
    prompt: str
    application: str
    terminology: str
    app_status: str
    app_misconception: str | None
    term_status: str
    scenario: dict
    reasoning_quote: str | None = None


@dataclass(frozen=True)
class LessonFixture:
    kicker: str
    title: str
    paragraphs: tuple[str, ...]
    definition: str
    worked: tuple[str, ...]
    terms: tuple[tuple[str, str], ...]
    reflection_question: str
    reflection_answer: str


@dataclass(frozen=True)
class DemoFixture:
    topic: Topic
    language: DemoLang
    status: Literal["active", "candidate_offline_only"]
    subject_title: str
    term: str
    source_id: str
    source_title: str
    source_page: int
    source_quote: str
    error_ids: tuple[str, ...]
    terminology_prompt: str
    bridgecheck: AttemptFixture
    bridgeback: AttemptFixture
    format: Literal["story", "visual", "steps"]
    lesson: LessonFixture


def _source_doc(topic: Topic):
    if topic in DEMOS:
        return DEMOS[topic]
    return CANDIDATE_DEMOS[topic]


def _osmosis_quote() -> str:
    return PACKS["osmosis"].excerpt


def _derivative_quote() -> str:
    return PACKS["derivative"].excerpt


def _physics_quote() -> str:
    doc = CANDIDATE_DEMOS["ohms_law"].pages[0].text
    return " ".join(doc.split())


def _chemistry_quote() -> str:
    doc = CANDIDATE_DEMOS["limiting_reactant"].pages[0].text
    return " ".join(doc.split())


def _build_fixtures() -> dict[tuple[Topic, DemoLang], DemoFixture]:
    bio_quote = _osmosis_quote()
    bio_source_id = PACKS["osmosis"].source_id
    math_quote = _derivative_quote()
    math_source_id = PACKS["derivative"].source_id
    phys_doc = _source_doc("ohms_law")
    phys_quote = _physics_quote()
    phys_source_id = phys_doc.pages[0].excerpt_id
    chem_doc = _source_doc("limiting_reactant")
    chem_quote = _chemistry_quote()
    chem_source_id = chem_doc.pages[0].excerpt_id

    fixtures: list[DemoFixture] = [
        # ---------------- BIOLOGY: osmosis ----------------
        DemoFixture(
            topic="osmosis",
            language="en",
            status="active",
            subject_title="Biology",
            term="osmosis",
            source_id=bio_source_id,
            source_title="Synthetic osmosis fixture",
            source_page=1,
            source_quote=bio_quote,
            error_ids=("reversed_gradient",),
            terminology_prompt=PACKS["osmosis"].terminology_prompt,
            bridgecheck=AttemptFixture(
                prompt=PACKS["osmosis"].application_prompt,
                application="B to A because water goes to less sugar.",
                terminology="evaporation",
                app_status="incorrect",
                app_misconception="reversed_gradient",
                term_status="incorrect",
                scenario={"concept": "osmosis", "jars": {"A": 1, "B": 5}},
                reasoning_quote="water goes to less sugar",
            ),
            bridgeback=AttemptFixture(
                prompt=BRIDGEBACK_PROMPT,
                application=BRIDGEBACK_APPLICATION,
                terminology="osmosis",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "osmosis", "jars": {"X": 4, "Y": 2}},
                reasoning_quote="X has more sugar",
            ),
            format="story",
            lesson=LessonFixture(
                kicker="Fixed synthetic story · Story Mode",
                title="Two jars, one water-permeable membrane",
                paragraphs=(
                    "Mira and Asha compare jar A, with 1% sugar, and jar B, with 5% sugar. The membrane lets water pass but keeps sugar in its jar. A synthetic learner first predicts that water will move from B to A because A is less concentrated.",
                    "That prediction reverses the net direction. Water is present on both sides and crosses both ways, but more water moves toward the side with higher solute concentration. The net movement is A to B: osmosis.",
                ),
                definition="Osmosis is the net movement of water through a selectively permeable membrane from the more dilute solution (higher water potential) toward the more concentrated solution (lower water potential). Here, pressure and temperature are equal and only water can cross.",
                worked=(
                    "Jar A contains 1% sugar and jar B contains 5%. The membrane passes water but blocks sugar. Water molecules cross in both directions, but the net movement is from A to B, toward the higher sugar concentration.",
                    "The synthetic BridgeCheck answer predicted B to A, toward the more dilute side. That reverses the concentration gradient: the scientifically supported direction is A to B.",
                ),
                terms=(
                    ("Solvent", "water, the substance moving across the membrane."),
                    ("Solute", "sugar, dissolved in the water and blocked by this membrane."),
                    ("Concentration gradient", "the difference between the 1% and 5% sugar solutions."),
                    ("Diffusion", "net movement down a concentration gradient; osmosis specifically describes water crossing a selectively permeable membrane."),
                ),
                reflection_question="Reflection: what if both jars had the same sugar concentration?",
                reflection_answer="Water molecules would still cross both ways, but equal conditions would produce no preferred net direction. The difference in concentration—not a one-way movement of water—is what explains the A-to-B net flow in this example.",
            ),
        ),
        DemoFixture(
            topic="osmosis",
            language="hi",
            status="active",
            subject_title="जीव विज्ञान",
            term="osmosis",
            source_id=bio_source_id,
            source_title="सिंथेटिक ऑस्मोसिस उदाहरण",
            source_page=1,
            source_quote=bio_quote,
            error_ids=("reversed_gradient",),
            terminology_prompt="कौन-सा शब्द चयनात्मक झिल्ली से होकर पानी के शुद्ध बहाव को बताता है: osmosis, evaporation या condensation?",
            bridgecheck=AttemptFixture(
                prompt="समान दाब पर झिल्ली केवल पानी को गुजरने देती है। A में 1% चीनी और B में 5% चीनी है। शुद्ध पानी का बहाव किस ओर होगा और क्यों?",
                application="पानी A से B जाएगा क्योंकि B में चीनी अधिक है।",
                terminology="evaporation",
                app_status="correct",
                app_misconception=None,
                term_status="incorrect",
                scenario={"concept": "osmosis", "jars": {"A": 1, "B": 5}},
                reasoning_quote="B में चीनी अधिक है",
            ),
            bridgeback=AttemptFixture(
                prompt="समान ताप व दाब पर जार X में 4% चीनी और जार Y में 2% चीनी है। केवल पानी गुजरता है। शुद्ध बहाव की दिशा बताएँ।",
                application="पानी Y से X जाएगा क्योंकि X में चीनी अधिक है।",
                terminology="osmosis",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "osmosis", "jars": {"X": 4, "Y": 2}},
                reasoning_quote="X में चीनी अधिक है",
            ),
            format="story",
            lesson=LessonFixture(
                kicker="स्थिर सिंथेटिक पाठ · TermBridge",
                title="सही समझ को अंग्रेज़ी शब्द से जोड़ें",
                paragraphs=(
                    "इस उदाहरण में उत्तर सही दिशा बताता है: पानी कम चीनी वाले घोल (A) से अधिक चीनी वाले घोल (B) की ओर जाता है।",
                    "अंतर केवल अंग्रेज़ी तकनीकी शब्द में था। Evaporation का अर्थ वाष्पीकरण है, जबकि झिल्ली से पानी का यह शुद्ध बहाव osmosis कहलाता है।",
                ),
                definition="Osmosis (परासरण) चयनात्मक रूप से पारगम्य झिल्ली के आर-पार पानी का शुद्ध बहाव है, जो अधिक तनु घोल से अधिक सांद्र घोल की ओर होता है।",
                worked=(
                    "जार A में 1% चीनी और जार B में 5% चीनी है। केवल पानी झिल्ली पार कर सकता है। इसलिए शुद्ध बहाव A से B की ओर होगा।",
                    "TermBridge में सही विचार को सीधे अंग्रेज़ी शब्द osmosis से जोड़ा गया ताकि परीक्षा या पाठ में शब्द की पहचान स्पष्ट रहे।",
                ),
                terms=(
                    ("Osmosis", "चयनात्मक झिल्ली से पानी का शुद्ध बहाव।"),
                    ("Evaporation", "द्रव का वाष्प (गैस) में बदलना — यह झिल्ली बहाव नहीं है।"),
                    ("Solute", "घुला हुआ पदार्थ, जैसे चीनी, जिसे यह झिल्ली रोकती है।"),
                ),
                reflection_question="चिंतन: यदि दोनों जारों में चीनी की मात्रा बराबर हो तो क्या होगा?",
                reflection_answer="पानी दोनों दिशाओं में बराबर दर से जाएगा, इसलिए किसी एक दिशा में शुद्ध बहाव नहीं होगा।",
            ),
        ),
        DemoFixture(
            topic="osmosis",
            language="hinglish",
            status="active",
            subject_title="Biology",
            term="osmosis",
            source_id=bio_source_id,
            source_title="Synthetic osmosis fixture",
            source_page=1,
            source_quote=bio_quote,
            error_ids=("reversed_gradient",),
            terminology_prompt="Selectively permeable membrane se net paani movement ko kya kehte hain: osmosis, evaporation ya condensation?",
            bridgecheck=AttemptFixture(
                prompt="Equal pressure par membrane sirf water pass karti hai. Jar C mein 2% sugar aur Jar D mein 6% sugar hai. Net water flow kidhar hoga?",
                application="D se C kyunki paani kam sugar ki taraf jaata hai.",
                terminology="osmosis",
                app_status="incorrect",
                app_misconception="reversed_gradient",
                term_status="correct",
                scenario={"concept": "osmosis", "jars": {"C": 2, "D": 6}},
                reasoning_quote="paani kam sugar ki taraf jaata hai",
            ),
            bridgeback=AttemptFixture(
                prompt="Equal pressure par Jar P mein 5% sugar aur Jar Q mein 1% sugar hai. Sirf water cross karta hai. Net flow aur reason batao.",
                application="Q se P jayega kyunki P mein sugar zyada hai.",
                terminology="osmosis",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "osmosis", "jars": {"P": 5, "Q": 1}},
                reasoning_quote="P mein sugar zyada hai",
            ),
            format="story",
            lesson=LessonFixture(
                kicker="Fixed synthetic story · Story Mode",
                title="English term sahi tha, direction reverse ho gayi thi",
                paragraphs=(
                    "BridgeCheck mein learner ne English term osmosis bilkul sahi chuna, par direction reverse bol di (D se C).",
                    "Yaad rakho: paani dono taraf jaata hai, lekin net flow hamesha higher sugar concentration ki taraf (C se D) hota hai.",
                ),
                definition="Osmosis = selectively permeable membrane ke through net water movement, dilute side se concentrated sugar side ki taraf.",
                worked=(
                    "Jar C (2%) aur Jar D (6%) mein sugar cross nahi kar sakti. Net water movement C → D hai.",
                    "BridgeBack mein naye pair (P 5% vs Q 1%) par Q → P sahi explanation aaya.",
                ),
                terms=(
                    ("Osmosis", "membrane ke through net water movement toward higher solute."),
                    ("Gradient", "do solutions ke beech concentration difference (2% vs 6%)."),
                    ("Reversed gradient", "paani ko dilute side ki taraf jaate hue maan lena."),
                ),
                reflection_question="Socho: agar P aur Q dono 3% sugar hote to net flow kya hota?",
                reflection_answer="Water molecules dono side cross karte, par koi preferred net direction nahi hoti.",
            ),
        ),
        # ---------------- MATHEMATICS: derivative ----------------
        DemoFixture(
            topic="derivative",
            language="en",
            status="active",
            subject_title="Mathematics",
            term="derivative",
            source_id=math_source_id,
            source_title="Synthetic derivative fixture",
            source_page=1,
            source_quote=math_quote,
            error_ids=("distance_as_speed",),
            terminology_prompt=PACKS["derivative"].terminology_prompt,
            bridgecheck=AttemptFixture(
                prompt="Position is x(t) = t² metres at time t seconds. Find the instantaneous speed at t = 3 s and explain your reasoning.",
                application="At t = 3 s the position is 9, so speed is 9 m/s.",
                terminology="derivative",
                app_status="incorrect",
                app_misconception="distance_as_speed",
                term_status="correct",
                scenario={"concept": "derivative", "a": 1, "b": 0, "c": 0, "seconds": 3},
                reasoning_quote="position is 9, so speed is 9 m/s",
            ),
            bridgeback=AttemptFixture(
                prompt="Position is x(t) = 2t² + 3t metres. Find the instantaneous velocity at t = 2 s and explain your calculation.",
                application="dx/dt = 4t + 3, so at t = 2 s velocity is 11 m/s.",
                terminology="derivative",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "derivative", "a": 2, "b": 3, "c": 0, "seconds": 2},
                reasoning_quote="dx/dt = 4t + 3, so at t = 2 s velocity is 11 m/s",
            ),
            format="steps",
            lesson=LessonFixture(
                kicker="Fixed synthetic steps · Step-by-Step Mode",
                title="Position is not instantaneous speed",
                paragraphs=(
                    "For x(t) = t², substituting t = 3 gives the position x(3) = 9 m, not how fast the object is moving at that instant.",
                    "To find instantaneous velocity, differentiate first: dx/dt = 2t. Evaluating at t = 3 s gives 6 m/s.",
                ),
                definition="The derivative dx/dt measures the instantaneous rate of change of position with respect to time—the slope of the tangent line to the position-time graph.",
                worked=(
                    "Step 1: Start with x(t) = t². Step 2: Apply the power rule to get v(t) = dx/dt = 2t.",
                    "Step 3: Substitute t = 3 s to get v(3) = 2(3) = 6 m/s, not 9 m/s.",
                ),
                terms=(
                    ("Derivative", "instantaneous rate of change (slope of the tangent)."),
                    ("Position", "where the object is at time t, measured in metres (m)."),
                    ("Velocity", "how fast position changes at an instant, measured in m/s."),
                ),
                reflection_question="Reflection: why can position and velocity have different units?",
                reflection_answer="Position is measured in metres (m), while velocity divides change in position by change in time, giving metres per second (m/s).",
            ),
        ),
        DemoFixture(
            topic="derivative",
            language="hi",
            status="active",
            subject_title="गणित",
            term="derivative",
            source_id=math_source_id,
            source_title="सिंथेटिक अवकलज उदाहरण",
            source_page=1,
            source_quote=math_quote,
            error_ids=("distance_as_speed",),
            terminology_prompt="तात्कालिक परिवर्तन की दर को क्या कहते हैं: derivative, integral या mean?",
            bridgecheck=AttemptFixture(
                prompt="दूरी x(t) = t² मीटर है। t = 3 सेकंड पर तात्कालिक चाल निकालें और अपनी गणना समझाएँ।",
                application="अवकलज 2t है, इसलिए t = 3 पर तात्कालिक चाल 6 m/s है।",
                terminology="integral",
                app_status="correct",
                app_misconception=None,
                term_status="incorrect",
                scenario={"concept": "derivative", "a": 1, "b": 0, "c": 0, "seconds": 3},
                reasoning_quote="अवकलज 2t है",
            ),
            bridgeback=AttemptFixture(
                prompt="स्थिति x(t) = 2t² + t मीटर है। t = 2 सेकंड पर तात्कालिक वेग निकालें।",
                application="dx/dt = 4t + 1, इसलिए t = 2 पर वेग 9 m/s है।",
                terminology="derivative",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "derivative", "a": 2, "b": 1, "c": 0, "seconds": 2},
                reasoning_quote="dx/dt = 4t + 1",
            ),
            format="steps",
            lesson=LessonFixture(
                kicker="स्थिर सिंथेटिक पाठ · TermBridge",
                title="गणना सही थी, अंग्रेज़ी शब्द की पहचान सुधारें",
                paragraphs=(
                    "यहाँ x(t) = t² का अवकलज 2t निकालकर t = 3 पर 6 m/s सही बताया गया।",
                    "परंतु अंग्रेज़ी शब्द integral चुना गया, जो संचय (accumulation) बताता है। तात्कालिक दर के लिए सही शब्द derivative है।",
                ),
                definition="Derivative (अवकलज) किसी क्षण पर परिवर्तन की तात्कालिक दर बताता है।",
                worked=(
                    "x(t) = t² → dx/dt = 2t → t = 3 s पर 6 m/s।",
                    "नए उदाहरण x(t) = 2t² + t पर dx/dt = 4t + 1 → t = 2 s पर 9 m/s।",
                ),
                terms=(
                    ("Derivative", "तात्कालिक परिवर्तन की दर (स्पर्श रेखा की ढाल)।"),
                    ("Integral", "परिवर्तनों का संचय — दर नहीं।"),
                    ("Mean", "मानों का औसत।"),
                ),
                reflection_question="चिंतन: dx/dt = 2t में समय बढ़ने पर वेग कैसे बदलता है?",
                reflection_answer="वेग समय के साथ रैखिक रूप से बढ़ता है: t = 2 पर 4 m/s और t = 3 पर 6 m/s।",
            ),
        ),
        DemoFixture(
            topic="derivative",
            language="hinglish",
            status="active",
            subject_title="Mathematics",
            term="derivative",
            source_id=math_source_id,
            source_title="Synthetic derivative fixture",
            source_page=1,
            source_quote=math_quote,
            error_ids=("distance_as_speed",),
            terminology_prompt="Instantaneous rate of change ko kya kehte hain: derivative, integral ya mean?",
            bridgecheck=AttemptFixture(
                prompt="Distance x(t) = t² metres hai. t = 3 s par instantaneous speed nikalo aur logic explain karo.",
                application="t² hai toh speed 9 m/s.",
                terminology="mean",
                app_status="incorrect",
                app_misconception="distance_as_speed",
                term_status="incorrect",
                scenario={"concept": "derivative", "a": 1, "b": 0, "c": 0, "seconds": 3},
                reasoning_quote="t² hai toh speed 9 m/s",
            ),
            bridgeback=AttemptFixture(
                prompt="Position x(t) = 3t² metres hai. t = 2 s par instantaneous velocity nikalo.",
                application="dx/dt = 6t, toh t = 2 s par velocity 12 m/s hai.",
                terminology="derivative",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "derivative", "a": 3, "b": 0, "c": 0, "seconds": 2},
                reasoning_quote="dx/dt = 6t",
            ),
            format="steps",
            lesson=LessonFixture(
                kicker="Fixed synthetic steps · Combined Practice",
                title="Pehle differentiate karo, phir t plug karo",
                paragraphs=(
                    "BridgeCheck mein t = 3 seedhe t² mein daalkar 9 m/s bol diya gaya — woh position hai, speed nahi.",
                    "Instantaneous velocity ke liye pehle derivative dx/dt = 2t nikaalte hain, aur uske English naam derivative ko yaad rakhte hain.",
                ),
                definition="Derivative = instantaneous rate of change (position-time graph ki tangent ka slope).",
                worked=(
                    "x(t) = t² → dx/dt = 2t → t = 3 s par 6 m/s (9 m/s nahi).",
                    "BridgeBack mein x(t) = 3t² ke liye dx/dt = 6t → t = 2 s par 12 m/s.",
                ),
                terms=(
                    ("Derivative", "instantaneous rate of change."),
                    ("Mean", "sirf values ka average."),
                    ("Distance vs speed", "distance metre (m) mein, speed m/s mein."),
                ),
                reflection_question="Socho: agar x(t) = 3t² ho to t = 0 par velocity kya hogi?",
                reflection_answer="dx/dt = 6t mein t = 0 rakhne par velocity 0 m/s hogi.",
            ),
        ),
        # ---------------- PHYSICS: ohms_law (candidate offline only) ----------------
        DemoFixture(
            topic="ohms_law",
            language="en",
            status="candidate_offline_only",
            subject_title="Physics",
            term="Ohm's law",
            source_id=phys_source_id,
            source_title="Ohm's law (candidate fixture)",
            source_page=1,
            source_quote=phys_quote,
            error_ids=("multiplied_vr", "inverted_ratio"),
            terminology_prompt="Which law states that at constant temperature, current through an ohmic resistor is directly proportional to voltage? A) Hooke's law B) Ohm's law C) Conservation of energy",
            bridgecheck=AttemptFixture(
                prompt="Circuit J (constant temperature): current I = 2 A flows through a resistor R = 6 Ω. Find the unknown voltage V and explain.",
                application="Using V = I × R, V = 2 × 6 = 12 V.",
                terminology="Hooke's law",
                app_status="correct",
                app_misconception=None,
                term_status="incorrect",
                scenario={"concept": "ohms_law", "label": "Circuit J", "unknown": "voltage", "voltage_v": 12, "resistance_ohm": 6},
                reasoning_quote="V = 2 × 6 = 12 V",
            ),
            bridgeback=AttemptFixture(
                prompt="Circuit K (constant temperature): current I = 3 A flows through a resistor R = 5 Ω. Find the unknown voltage V and explain.",
                application="Since V = I × R, V = 3 × 5 = 15 V.",
                terminology="Ohm's law",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "ohms_law", "label": "Circuit K", "unknown": "voltage", "voltage_v": 15, "resistance_ohm": 5},
                reasoning_quote="V = 3 × 5 = 15 V",
            ),
            format="visual",
            lesson=LessonFixture(
                kicker="Fixed synthetic visual guide · TermBridge",
                title="Correct circuit calculation, mismatched law name",
                paragraphs=(
                    "For Circuit J, computing V = I × R = 2 × 6 = 12 V is completely accurate.",
                    "However, Hooke's law describes springs, not resistors. At constant temperature, V = I × R is Ohm's law.",
                ),
                definition="Ohm's law states that at constant temperature, the current (I) through an ohmic resistor is directly proportional to the voltage (V) across it: V = I × R.",
                worked=(
                    "Circuit J: I = 2 A, R = 6 Ω → V = 2 × 6 = 12 V.",
                    "Circuit K: I = 3 A, R = 5 Ω → V = 3 × 5 = 15 V. Both follow Ohm's law.",
                ),
                terms=(
                    ("Ohm's law", "V = I × R for an ohmic resistor at constant temperature."),
                    ("Hooke's law", "force vs extension for an elastic spring — unrelated to circuits."),
                    ("Ohms (Ω)", "unit of electrical resistance."),
                ),
                reflection_question="Reflection: why does the definition specify constant temperature?",
                reflection_answer="Heating a conductor can change its resistance, so I stays strictly proportional to V only at constant temperature.",
            ),
        ),
        DemoFixture(
            topic="ohms_law",
            language="hi",
            status="candidate_offline_only",
            subject_title="भौतिक विज्ञान",
            term="Ohm's law",
            source_id=phys_source_id,
            source_title="ओम का नियम (उम्मीदवार उदाहरण)",
            source_page=1,
            source_quote=phys_quote,
            error_ids=("multiplied_vr", "inverted_ratio"),
            terminology_prompt="स्थिर तापमान पर ओमिक प्रतिरोधक में धारा वोल्टता के समानुपाती होती है — यह कौन-सा नियम है: Hooke's law, Ohm's law या Conservation of energy?",
            bridgecheck=AttemptFixture(
                prompt="परिपथ A (स्थिर तापमान): V = 12 V स्रोत को R = 4 Ω प्रतिरोधक से जोड़ा गया है। अज्ञात धारा I ज्ञात करें और समझाएँ।",
                application="धारा I = V × R = 12 × 4 = 48 A है।",
                terminology="Ohm's law",
                app_status="incorrect",
                app_misconception="multiplied_vr",
                term_status="correct",
                scenario={"concept": "ohms_law", "label": "Circuit A", "unknown": "current", "voltage_v": 12, "resistance_ohm": 4},
                reasoning_quote="12 × 4 = 48 A",
            ),
            bridgeback=AttemptFixture(
                prompt="परिपथ B (स्थिर तापमान): V = 18 V स्रोत को R = 6 Ω प्रतिरोधक से जोड़ा गया है। अज्ञात धारा I ज्ञात करें।",
                application="I = V / R = 18 / 6 = 3 A है।",
                terminology="Ohm's law",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "ohms_law", "label": "Circuit B", "unknown": "current", "voltage_v": 18, "resistance_ohm": 6},
                reasoning_quote="I = V / R = 18 / 6 = 3 A",
            ),
            format="visual",
            lesson=LessonFixture(
                kicker="स्थिर सिंथेटिक आरेख पाठ · Labelled Visual",
                title="धारा निकालने के लिए V को R से भाग दें, गुणा नहीं",
                paragraphs=(
                    "परिपथ A में V = 12 V और R = 4 Ω के लिए I = 12 × 4 = 48 A निकाला गया। अधिक प्रतिरोध धारा को घटाता है, बढ़ाता नहीं।",
                    "V = I × R को I के लिए हल करने पर I = V / R मिलता है।",
                ),
                definition="ओम के नियम (Ohm's law) के अनुसार स्थिर तापमान पर I = V / R, जहाँ V वोल्ट (V) में, I एम्पियर (A) में और R ओम (Ω) में है।",
                worked=(
                    "परिपथ A: I = V / R = 12 / 4 = 3 A (48 A नहीं)।",
                    "परिपथ B: I = 18 / 6 = 3 A — प्रतिरोध बढ़ने से उसी अनुपात में वोल्टता चाहिए।",
                ),
                terms=(
                    ("Voltage (V)", "वोल्टता — धारा को चलाने वाला विभवांतर।"),
                    ("Resistance (R)", "प्रतिरोध — धारा प्रवाह का विरोध।"),
                    ("Current (I)", "धारा — एम्पियर (A) में मापी जाती है।"),
                ),
                reflection_question="चिंतन: समान 12 V पर यदि प्रतिरोध 4 Ω से 8 Ω हो जाए तो धारा पर क्या असर होगा?",
                reflection_answer="I = 12 / 8 = 1.5 A — प्रतिरोध दोगुना होने पर धारा आधी हो जाएगी।",
            ),
        ),
        DemoFixture(
            topic="ohms_law",
            language="hinglish",
            status="candidate_offline_only",
            subject_title="Physics",
            term="Ohm's law",
            source_id=phys_source_id,
            source_title="Ohm's law (candidate fixture)",
            source_page=1,
            source_quote=phys_quote,
            error_ids=("multiplied_vr", "inverted_ratio"),
            terminology_prompt="Constant temperature par ohmic resistor mein current voltage ke directly proportional hota hai — kaunsa law hai: Hooke's law, Ohm's law ya Conservation of energy?",
            bridgecheck=AttemptFixture(
                prompt="Circuit N (constant temperature): V = 20 V aur current I = 4 A hai. Unknown resistance R nikalo aur explain karo.",
                application="R = I / V = 4 / 20 = 0.2 Ω.",
                terminology="Conservation of energy",
                app_status="incorrect",
                app_misconception="inverted_ratio",
                term_status="incorrect",
                scenario={"concept": "ohms_law", "label": "Circuit N", "unknown": "resistance", "voltage_v": 20, "resistance_ohm": 5},
                reasoning_quote="R = I / V = 4 / 20 = 0.2 Ω",
            ),
            bridgeback=AttemptFixture(
                prompt="Circuit P (constant temperature): V = 24 V aur current I = 6 A hai. Unknown resistance R nikalo.",
                application="R = V / I = 24 / 6 = 4 Ω.",
                terminology="Ohm's law",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "ohms_law", "label": "Circuit P", "unknown": "resistance", "voltage_v": 24, "resistance_ohm": 4},
                reasoning_quote="R = V / I = 24 / 6 = 4 Ω",
            ),
            format="steps",
            lesson=LessonFixture(
                kicker="Fixed synthetic steps · Combined Practice",
                title="Resistance formula ulta mat karo: R = V / I",
                paragraphs=(
                    "Circuit N mein I / V karke 0.2 Ω nikal diya gaya, jo inverted ratio error hai.",
                    "V = I × R se dono side ko I se divide karne par R = V / I milta hai — is relationship ko Ohm's law kehte hain.",
                ),
                definition="Ohm's law: constant temperature par V = I × R, isliye R = V / I.",
                worked=(
                    "Circuit N: R = 20 / 4 = 5 Ω (4 / 20 nahi).",
                    "Circuit P: R = 24 / 6 = 4 Ω.",
                ),
                terms=(
                    ("Ohm's law", "V = I × R (constant temperature par)."),
                    ("Inverted ratio", "V / I ki jagah I / V divide karna."),
                    ("Ohms (Ω)", "resistance ki SI unit."),
                ),
                reflection_question="Socho: agar 24 V par resistance 4 Ω se 12 Ω ho jaye to current kitna hoga?",
                reflection_answer="I = V / R = 24 / 12 = 2 A.",
            ),
        ),
        # ---------------- CHEMISTRY: limiting_reactant (candidate offline only) ----------------
        DemoFixture(
            topic="limiting_reactant",
            language="en",
            status="candidate_offline_only",
            subject_title="Chemistry",
            term="limiting reactant",
            source_id=chem_source_id,
            source_title="Limiting reactant (candidate fixture)",
            source_page=1,
            source_quote=chem_quote,
            error_ids=("smaller_moles_only", "larger_amount_excess_only"),
            terminology_prompt="Which term describes the reactant that is completely consumed first and limits product formed? A) excess reactant B) limiting reactant C) catalyst",
            bridgecheck=AttemptFixture(
                prompt="Reaction A: 2H2 + O2 → 2H2O. Given 3 mol H2 and 2 mol O2, which reactant is consumed first and why?",
                application="H2 is consumed first because 3/2 = 1.5 is smaller than 2/1 = 2.",
                terminology="excess reactant",
                app_status="correct",
                app_misconception=None,
                term_status="incorrect",
                scenario={"concept": "limiting_reactant", "label": "Reaction A", "equation": "2H2 + O2 → 2H2O", "moles_a": 3, "moles_b": 2},
                reasoning_quote="3/2 = 1.5 is smaller than 2/1 = 2",
            ),
            bridgeback=AttemptFixture(
                prompt="Reaction B: 2H2 + O2 → 2H2O. Given 5 mol H2 and 2 mol O2, which reactant runs out first and why?",
                application="O2 runs out first because 2/1 = 2 is smaller than 5/2 = 2.5.",
                terminology="limiting reactant",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "limiting_reactant", "label": "Reaction B", "equation": "2H2 + O2 → 2H2O", "moles_a": 5, "moles_b": 2},
                reasoning_quote="2/1 = 2 is smaller than 5/2 = 2.5",
            ),
            format="steps",
            lesson=LessonFixture(
                kicker="Fixed synthetic steps · TermBridge",
                title="Correct mole ratio, swapped reactant label",
                paragraphs=(
                    "For Reaction A, dividing moles by coefficients gives H2: 3/2 = 1.5 and O2: 2/1 = 2, so H2 genuinely runs out first.",
                    "The reactant consumed first is called the limiting reactant — not the excess reactant (which is the one left over).",
                ),
                definition="The limiting reactant has the smaller moles / stoichiometric coefficient ratio, is consumed completely first, and determines the maximum product formed.",
                worked=(
                    "Reaction A (3 mol H2, 2 mol O2): H2 = 3/2 = 1.5 < O2 = 2/1 = 2 → H2 is the limiting reactant.",
                    "Reaction B (5 mol H2, 2 mol O2): H2 = 5/2 = 2.5 > O2 = 2/1 = 2 → O2 is the limiting reactant.",
                ),
                terms=(
                    ("Limiting reactant", "reactant with the smaller moles/coefficient ratio; consumed first."),
                    ("Excess reactant", "reactant left over after the reaction stops."),
                    ("Stoichiometric coefficient", "balancing number in front of each formula."),
                ),
                reflection_question="Reflection: why can't we just pick the reactant with fewer raw moles?",
                reflection_answer="Because balanced equations consume reactants in fixed coefficient ratios, such as 2 mol H2 for every 1 mol O2.",
            ),
        ),
        DemoFixture(
            topic="limiting_reactant",
            language="hi",
            status="candidate_offline_only",
            subject_title="रसायन विज्ञान",
            term="limiting reactant",
            source_id=chem_source_id,
            source_title="सीमांत अभिकारक (उम्मीदवार उदाहरण)",
            source_page=1,
            source_quote=chem_quote,
            error_ids=("smaller_moles_only", "larger_amount_excess_only"),
            terminology_prompt="कौन-सा शब्द उस अभिकारक को बताता है जो पहले पूरी तरह समाप्त होता है और उत्पाद की मात्रा सीमित करता है: excess reactant, limiting reactant या catalyst?",
            bridgecheck=AttemptFixture(
                prompt="अभिक्रिया C: N2 + 3H2 → 2NH3 में 2 mol N2 और 4.5 mol H2 दिए हैं। कौन-सा अभिकारक पहले समाप्त होगा और क्यों?",
                application="N2 पहले समाप्त होगा क्योंकि 2 मोल, 4.5 मोल से कम है।",
                terminology="limiting reactant",
                app_status="incorrect",
                app_misconception="smaller_moles_only",
                term_status="correct",
                scenario={"concept": "limiting_reactant", "label": "Reaction C", "equation": "N2 + 3H2 → 2NH3", "moles_a": 2, "moles_b": 4.5},
                reasoning_quote="2 मोल, 4.5 मोल से कम है",
            ),
            bridgeback=AttemptFixture(
                prompt="अभिक्रिया D: 2H2 + O2 → 2H2O में 3 mol H2 और 2 mol O2 दिए हैं। कौन-सा अभिकारक पहले समाप्त होगा?",
                application="H2 पहले समाप्त होगा क्योंकि 3/2 = 1.5, 2/1 = 2 से कम है।",
                terminology="limiting reactant",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "limiting_reactant", "label": "Reaction D", "equation": "2H2 + O2 → 2H2O", "moles_a": 3, "moles_b": 2},
                reasoning_quote="3/2 = 1.5, 2/1 = 2 से कम है",
            ),
            format="visual",
            lesson=LessonFixture(
                kicker="स्थिर सिंथेटिक आरेख पाठ · Labelled Visual",
                title="केवल कच्चे मोल न देखें — गुणांक से भाग दें",
                paragraphs=(
                    "अभिक्रिया C में N2 के 2 मोल कम दिखते हैं, लेकिन हर 1 मोल N2 के लिए 3 मोल H2 लगते हैं।",
                    "अनुपात की तुलना करें: N2 = 2/1 = 2, और H2 = 4.5/3 = 1.5। इसलिए H2 पहले समाप्त होता है।",
                ),
                definition="सीमांत अभिकारक (limiting reactant) वह है जिसका (मोल / समीकरण गुणांक) अनुपात सबसे कम हो।",
                worked=(
                    "अभिक्रिया C: N2 → 2/1 = 2, H2 → 4.5/3 = 1.5 ⇒ H2 सीमांत अभिकारक।",
                    "अभिक्रिया D: H2 → 3/2 = 1.5, O2 → 2/1 = 2 ⇒ H2 सीमांत अभिकारक।",
                ),
                terms=(
                    ("Limiting reactant", "छोटे मोल/गुणांक अनुपात वाला अभिकारक।"),
                    ("Raw moles", "गुणांक से भाग दिए बिना मोल की संख्या — सीधे तुलना गलत होती है।"),
                    ("Exact tie", "जब दोनों अनुपात बराबर हों और कुछ भी अतिरिक्त न बचे।"),
                ),
                reflection_question="चिंतन: यदि दोनों अभिकारकों का (मोल/गुणांक) अनुपात बराबर हो तो क्या बचेगा?",
                reflection_answer="कोई भी अभिकारक अतिरिक्त (excess) नहीं बचेगा; दोनों पूरी तरह समाप्त हो जाएँगे।",
            ),
        ),
        DemoFixture(
            topic="limiting_reactant",
            language="hinglish",
            status="candidate_offline_only",
            subject_title="Chemistry",
            term="limiting reactant",
            source_id=chem_source_id,
            source_title="Limiting reactant (candidate fixture)",
            source_page=1,
            source_quote=chem_quote,
            error_ids=("smaller_moles_only", "larger_amount_excess_only"),
            terminology_prompt="Jo reactant pehle poora consume hota hai aur product limit karta hai, usse kya kehte hain: excess reactant, limiting reactant ya catalyst?",
            bridgecheck=AttemptFixture(
                prompt="Reaction E: 2H2 + O2 → 2H2O mein 4 mol H2 aur 2 mol O2 diye hain. Kaunsa reactant pehle khatam hoga (ya exact tie hai)?",
                application="H2 limiting hai kyunki uske moles zyada (4 mol) hain.",
                terminology="catalyst",
                app_status="incorrect",
                app_misconception="larger_amount_excess_only",
                term_status="incorrect",
                scenario={"concept": "limiting_reactant", "label": "Reaction E", "equation": "2H2 + O2 → 2H2O", "moles_a": 4, "moles_b": 2},
                reasoning_quote="uske moles zyada (4 mol) hain",
            ),
            bridgeback=AttemptFixture(
                prompt="Reaction F: 2CO + O2 → 2CO2 mein 3 mol CO aur 2 mol O2 diye hain. Kaunsa reactant limiting hai aur kyun?",
                application="CO limiting hai kyunki 3/2 = 1.5, 2/1 = 2 se kam hai.",
                terminology="limiting reactant",
                app_status="correct",
                app_misconception=None,
                term_status="correct",
                scenario={"concept": "limiting_reactant", "label": "Reaction F", "equation": "2CO + O2 → 2CO2", "moles_a": 3, "moles_b": 2},
                reasoning_quote="3/2 = 1.5, 2/1 = 2 se kam hai",
            ),
            format="steps",
            lesson=LessonFixture(
                kicker="Fixed synthetic steps · Combined Practice",
                title="Exact tie check: dono ratio equal = koi excess nahi",
                paragraphs=(
                    "Reaction E mein H2 = 4/2 = 2 aur O2 = 2/1 = 2. Dono ratio exact barabar hain, isliye yeh exact stoichiometric tie hai.",
                    "Zyada moles ka matlab limiting reactant nahi hota; hamesha moles / coefficient compare karo.",
                ),
                definition="Limiting reactant = smaller (moles / coefficient) ratio. Agar dono ratios equal hon to exact tie hota hai aur dono reactants completely consume ho jaate hain.",
                worked=(
                    "Reaction E (4 mol H2, 2 mol O2): 4/2 = 2 aur 2/1 = 2 → exact tie.",
                    "Reaction F (3 mol CO, 2 mol O2): 3/2 = 1.5 < 2/1 = 2 → CO limiting reactant.",
                ),
                terms=(
                    ("Exact tie", "dono reactants ke moles/coefficient ratios barabar hona."),
                    ("Limiting reactant", "sabse pehle khatam hone wala reactant."),
                    ("Catalyst", "reaction ki speed badhata hai, consume nahi hota."),
                ),
                reflection_question="Socho: agar Reaction F mein 4 mol CO aur 2 mol O2 hote to kya hota?",
                reflection_answer="4/2 = 2 aur 2/1 = 2, isliye tab exact tie hota.",
            ),
        ),
    ]
    return {(item.topic, item.language): item for item in fixtures}


_FIXTURES = _build_fixtures()


def _parse_query(topic: str | None, lang: str | None) -> tuple[Topic, DemoLang]:
    selected_topic = "osmosis" if topic is None else topic.strip().lower()
    selected_lang = "en" if lang is None else lang.strip().lower()
    if selected_topic not in TOPICS:
        raise InvalidOfflineDemoQuery(f"Unsupported offline demo topic: {selected_topic}")
    if selected_lang not in LANGUAGES:
        raise InvalidOfflineDemoQuery(f"Unsupported offline demo language: {selected_lang}")
    return selected_topic, selected_lang  # type: ignore[return-value]


def _make_evidence(
    status: str,
    response: str,
    reasoning_quote: str | None,
    source_quote: str,
) -> Evidence:
    excerpt = reasoning_quote if (reasoning_quote and reasoning_quote in response) else response
    return Evidence(
        status=status,  # type: ignore[arg-type]
        response=response,
        clarification=None,
        excerpt=excerpt[:240],
        reasoning=reasoning_quote if (reasoning_quote and reasoning_quote in response) else None,
        source=source_quote,
    )


def _derive_insights(fixture: DemoFixture, base_finding, transfer_finding) -> dict:
    before = Attempt(
        concept=base_finding.concept.score,
        terminology=base_finding.terminology.score,
        outcome=base_finding.outcome,
        applicationEvidence=_make_evidence(
            fixture.bridgecheck.app_status,
            fixture.bridgecheck.application,
            fixture.bridgecheck.reasoning_quote,
            fixture.source_quote,
        ),
        terminologyEvidence=_make_evidence(
            fixture.bridgecheck.term_status,
            fixture.bridgecheck.terminology,
            None,
            fixture.source_quote,
        ),
        misconception=base_finding.concept.misconception,
        clarificationSkipped=False,
    )
    after = Attempt(
        concept=transfer_finding.concept.score,
        terminology=transfer_finding.terminology.score,
        outcome=transfer_finding.outcome,
        applicationEvidence=_make_evidence(
            fixture.bridgeback.app_status,
            fixture.bridgeback.application,
            fixture.bridgeback.reasoning_quote,
            fixture.source_quote,
        ),
        terminologyEvidence=_make_evidence(
            fixture.bridgeback.term_status,
            fixture.bridgeback.terminology,
            None,
            fixture.source_quote,
        ),
        misconception=transfer_finding.concept.misconception,
        clarificationSkipped=False,
    )
    concept_change = insight_change(before.concept, after.concept)
    term_change = insight_change(before.terminology, after.terminology)

    # Map real finding intervention recommendation through existing Journey contract.
    recommended_choice = {
        Outcome.LIKELY_LANGUAGE_GAP: "term_only",
        Outcome.POSSIBLE_CONCEPT_GAP: "concept",
        Outcome.POSSIBLE_MIXED_GAP: "both",
        Outcome.UNDERSTANDING_DEMONSTRATED: "extension",
        Outcome.INCONCLUSIVE: "learner_choice",
    }[base_finding.outcome]
    completed = ["concept", "term_only"] if recommended_choice == "both" else [recommended_choice]
    journey = Journey(
        recommended=recommended_choice,  # type: ignore[arg-type]
        selected=recommended_choice,  # type: ignore[arg-type]
        override=False if recommended_choice != "learner_choice" else None,
        format=fixture.format,
        completed=completed,  # type: ignore[arg-type]
        combinedCompleted=recommended_choice == "both",
        bridgeBackCompleted=True,
    )
    comparison = Comparison(
        concept=concept_change,
        terminology=term_change,
        pattern=insight_pattern(concept_change, term_change, after.outcome),
        misconception=insight_misconception(before, after),
    )
    payload = Complete(
        state="complete",
        language=fixture.language,
        topic=fixture.topic,
        sourceId=fixture.source_id,
        sourceTitle=fixture.source_title,
        sourcePage=fixture.source_page,
        baseline=before,
        reassessment=after,
        comparison=comparison,
        journey=journey,
        nextStep=NEXT[after.outcome],  # type: ignore[arg-type]
    )
    return payload.model_dump(mode="json")


def build_offline_demo(topic: str | None = None, lang: str | None = None) -> dict:
    selected_topic, selected_lang = _parse_query(topic, lang)
    fixture = _FIXTURES[(selected_topic, selected_lang)]

    observations = {
        **OBSERVATIONS,
        (fixture.topic, "application", fixture.bridgecheck.application): (
            fixture.bridgecheck.app_status,
            fixture.bridgecheck.app_misconception,
        ),
        (fixture.topic, "terminology", fixture.bridgecheck.terminology): (
            fixture.bridgecheck.term_status,
            None,
        ),
        (fixture.topic, "application", fixture.bridgeback.application): (
            fixture.bridgeback.app_status,
            fixture.bridgeback.app_misconception,
        ),
        (fixture.topic, "terminology", fixture.bridgeback.terminology): (
            fixture.bridgeback.term_status,
            None,
        ),
    }
    provider = MockProvider(observations)
    reference = PACKS.get(fixture.topic) or Reference(
        concept_id=fixture.topic,
        source_id=fixture.source_id,
        excerpt=fixture.source_quote,
        application_prompt=fixture.bridgecheck.prompt,
        terminology_prompt=fixture.terminology_prompt,
        error_ids=fixture.error_ids,
    )

    attempts = (
        ("bridgecheck", fixture.bridgecheck),
        ("bridgeback", fixture.bridgeback),
    )
    findings = {}
    results = {}
    for stage, item in attempts:
        answers = Assessment(
            concept_id=fixture.topic,
            application=item.application,
            terminology=item.terminology,
        )
        finding = assess(answers, reference, provider)
        findings[stage] = finding
        results[stage] = {
            "prompt": item.prompt,
            "responses": {
                "application": answers.application,
                "terminology": answers.terminology,
            },
            "finding": finding.model_dump(mode="json"),
        }

    # Preserve exact intervention payload for default osmosis/en compatibility.
    if fixture.topic == "osmosis" and fixture.language == "en":
        intervention = {
            "choice": "both",
            "format": "story",
            "completed": ["concept", "term_only"],
        }
    else:
        outcome = findings["bridgecheck"].outcome
        choice = {
            Outcome.LIKELY_LANGUAGE_GAP: "term_only",
            Outcome.POSSIBLE_CONCEPT_GAP: "concept",
            Outcome.POSSIBLE_MIXED_GAP: "both",
            Outcome.UNDERSTANDING_DEMONSTRATED: "extension",
            Outcome.INCONCLUSIVE: "learner_choice",
        }[outcome]
        intervention = {
            "choice": choice,
            "format": fixture.format,
            "completed": ["concept", "term_only"] if choice == "both" else [choice],
        }

    return {
        "label": OFFLINE_DEMO_LABEL,
        "topic": fixture.topic,
        "language": fixture.language,
        "status": fixture.status,
        "statusLabel": CANDIDATE_STATUS_LABEL if fixture.status != "active" else "Active",
        "subjectTitle": fixture.subject_title,
        "term": fixture.term,
        "source": {
            "id": fixture.source_id,
            "title": fixture.source_title,
            "page": fixture.source_page,
            "quote": fixture.source_quote,
        },
        "scenarios": {
            "bridgecheck": fixture.bridgecheck.scenario,
            "bridgeback": fixture.bridgeback.scenario,
        },
        **results,
        "intervention": intervention,
        "lesson": {
            "kicker": fixture.lesson.kicker,
            "title": fixture.lesson.title,
            "paragraphs": list(fixture.lesson.paragraphs),
            "definition": fixture.lesson.definition,
            "worked": list(fixture.lesson.worked),
            "terms": [[k, v] for k, v in fixture.lesson.terms],
            "reflectionQuestion": fixture.lesson.reflection_question,
            "reflectionAnswer": fixture.lesson.reflection_answer,
        },
        "insights": _derive_insights(fixture, findings["bridgecheck"], findings["bridgeback"]),
    }
