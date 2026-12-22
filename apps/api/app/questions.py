import re
from typing import Annotated, Literal

from pydantic import Field, create_model

from .content import DEMOS
from .materials import Document, Problem, suspicious
from .models import Strict
from .synthetic import PACKS

Text = Annotated[str, Field(min_length=1, max_length=1200)]


class Gradient(Strict):
    concentrations: dict[Text, Annotated[int, Field(ge=0, le=100)]] = Field(min_length=2, max_length=2)
    water_passes: bool
    solute_passes: bool
    equal_pressure: bool

    def prediction(self):
        if not self.water_passes:
            return "none"
        if self.solute_passes or not self.equal_pressure:
            return None
        low, high = sorted(self.concentrations, key=self.concentrations.get)
        return high if self.concentrations[low] != self.concentrations[high] else "none"


class Motion(Strict):
    # x = a*t² + b*t + c in metres
    a: int
    b: int
    c: int
    seconds: int

    def prediction(self):
        return str(2 * self.a * self.seconds + self.b)


class Pair(Strict):
    scenario: Gradient | Motion | None = None
    concept: Text
    application: Text
    terminology: Text
    expected_application: Text
    term: Text
    variants: list[Text] = Field(min_length=1, max_length=8)
    misconceptions: dict[str, Text] = Field(min_length=1, max_length=6)
    rubric: Text
    excerpt_id: Text
    quote: str = Field(min_length=1, max_length=12000)


class Review(Strict):
    grounded: bool
    independent: bool
    safe: bool


RUBRIC = ("Application: correct prediction with reason, partial for a correct result with insufficient reasoning, "
          "incorrect for an explicit listed misconception. Term: correct equivalent, "
          "partial related idea, incorrect wrong term. Otherwise abstain.")


def predefined(key):
    pack = PACKS[key]
    page = DEMOS[key].pages[0]
    bio = key == "osmosis"
    scenario = (Gradient(concentrations={"A": 1, "B": 5}, water_passes=True,
                         solute_passes=False, equal_pressure=True) if bio else
                Motion(a=1, b=0, c=0, seconds=3))
    return Pair(scenario=scenario, concept=key, application=pack.application_prompt if bio else
                "Position x=t² metres at time t seconds. How fast and in which "
                "direction is the object moving at 3 seconds? Explain.",
                terminology=pack.terminology_prompt.replace("condensation", "filtration"),
                expected_application=("A to B because B has more sugar." if bio else
                                      "Slope 2t at 3 gives +6 m/s."),
                term=key, variants=["osmosis", "osmozis", "ऑस्मोसिस"] if bio else
                ["derivative", "first derivative", "डेरिवेटिव"],
                misconceptions=({"reversed_gradient": "Water moves to lower sugar",
                                 "solute_crosses": "Sugar crosses the membrane"} if bio else
                                {"distance_as_speed": "Position equals velocity",
                                 "average": "Use x/t for instantaneous velocity"}),
                rubric=RUBRIC, excerpt_id=page.excerpt_id, quote=page.text)


def check(pair, page, concept):
    terms = [pair.term, *pair.variants]
    if (any(not re.fullmatch(r"[a-zA-Z0-9_-]{1,60}", key)
            for key in pair.misconceptions)
            or re.search(r"(?i)\b(?:correct answer|answer key|answer is)\b|\bsolution\s*[:=]|"
                         r"<[^>]+>|https?://", pair.application + " " + pair.terminology)):
        raise Problem(422, "Unsafe question metadata or content")
    if (pair.concept != concept or pair.excerpt_id != page.excerpt_id
            or len(pair.quote.strip()) < 40 or pair.quote not in page.text
            or pair.term.casefold() not in pair.quote.casefold()
            or not pair.term.isascii() or not any(c.isalpha() for c in pair.term)
            or pair.term.casefold() not in pair.terminology.casefold()
            or any(not v.strip() or re.search(r"(?<!\w)" + re.escape(v.strip()) +
                                             r"(?!\w)", pair.application, re.I)
                   for v in terms)
            or any(not v.strip() for v in (pair.application, pair.expected_application,
                                           pair.rubric, *pair.misconceptions.values()))
            or suspicious(pair.model_dump_json())):
        raise Problem(422, "Unsupported, unsafe or leaking question pair")


def generate(doc: Document, concept, page_number, ai):
    if page_number > len(doc.pages) or page_number < 1:
        raise Problem(422, "Select a valid source page")
    page = doc.pages[page_number-1]
    if suspicious(page.text + "\n" + concept) or not concept.strip():
        raise Problem(422, "Source or concept requires review")
    if concept in DEMOS and doc == DEMOS[concept]:
        pair = predefined(concept)
    else:
        if len(page.text) > 12000:
            raise Problem(422, "Paste a shorter source section")
        data = dict(concept=concept, source=page.model_dump())
        # The caller owns these identifiers. Constrain generation as well as
        # checking the returned pair before independent grounding review.
        scoped_pair = create_model(
            "SelectedPair", __base__=Pair,
            concept=(Literal[concept], ...), excerpt_id=(Literal[page.excerpt_id], ...))
        pair = ai.ask(
            "Construct a diagnostic pair strictly within source.text. No outside "
            "examples or facts. Use ONLY the scenario and quantities from this page. "
            "scenario: for two sugar solutions give label to percentage concentrations, "
            "water_passes, solute_passes and equal_pressure. For position a*t²+b*t+c "
            "give integer coefficients a,b,c and seconds. Otherwise null. "
            "application: ask a concrete prediction or calculation AND why, ending "
            "with a question mark. Do not provide the solution or technical term. "
            "terminology: a separate English definition question containing all "
            "three options in this same string, formatted 'Which ...? A) ... B) ... C) ...'. "
            "Use three terms found in source.text, including the exact target term. "
            "expected_application: worked answer with reasoning to application ONLY. "
            "term: correct English option without letter. variants: include term itself, "
            "no distractors. misconceptions: map short snake_case IDs to errors. "
            "rubric: criteria for both dimensions. Copy concept and excerpt_id exactly. "
            "quote: copy one continuous source.text span including line breaks exactly "
            "covering both questions and worked reasoning. If inadequate use 'unsupported'.",
            data, scoped_pair)
        check(pair, page, concept)
        if pair.scenario and pair.scenario.prediction() is None:
            raise Problem(422, "Unsupported gradient conditions")
        review = ai.ask(
            "Independently verify every claim and expected answer against the quote "
            "in context. Verify scenario labels, conditions and coefficients match the prompt. Check misconception descriptions are errors. Require a solvable "
            "application without terminology, separate recognition choices without "
            "solution leakage, no embedded commands or secrets. False if uncertain.",
            {**data, "candidate": pair.model_dump()}, Review)
        if not all(review.model_dump().values()):
            raise Problem(422, "Question support uncertain. Choose another section.")
    check(pair, page, concept)
    return pair
