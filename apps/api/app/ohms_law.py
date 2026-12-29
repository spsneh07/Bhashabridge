"""Candidate Ohm's Law ConceptAdapter (Physics) — INACTIVE until owner acceptance.

Conforms to the full ``ConceptAdapter`` contract in ``docs/ADAPTER_CONTRACT.md``
without adding subject-specific branches to shared validators or activating Physics
for normal learners. Register only in isolated tests via ``register_adapter``.
"""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
import re
from typing import Any, Iterable

from .adapters import ConceptAdapter, ScenarioVerdict
from .claims import NEGATED, assertions, claims
from .content import CANDIDATE_DEMOS
from .diagrams import CircuitDiagram
from .materials import FailureKind, Problem
from .questions import RUBRIC, Circuit, Pair

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# 16 scientifically distinct circuits covering all 3 unknowns and signed polarity.
# Tuple: (voltage_v, resistance_ohm, unknown, circuit_label)
_CIRCUIT_POOL: tuple[tuple[int, int, str, str], ...] = (
    (12, 4, "current", "Circuit A"),
    (18, 6, "current", "Circuit B"),
    (9, 2, "current", "Circuit C"),
    (-12, 4, "current", "Circuit D"),
    (24, 8, "current", "Circuit E"),
    (15, 5, "current", "Circuit F"),
    (6, 4, "current", "Circuit G"),
    (-18, 6, "current", "Circuit H"),
    (10, 5, "voltage", "Circuit J"),
    (20, 4, "voltage", "Circuit K"),
    (-12, 3, "voltage", "Circuit L"),
    (14, 7, "voltage", "Circuit M"),
    (16, 4, "resistance", "Circuit N"),
    (24, 6, "resistance", "Circuit P"),
    (15, 3, "resistance", "Circuit Q"),
    (30, 10, "resistance", "Circuit R"),
)


def _local(language: str, en: str, hi: str, hinglish: str) -> str:
    return (en, hi, hinglish)[("en", "hi", "hinglish").index(language)]


def _fmt_num(value: Fraction | float | int) -> str:
    frac = value if isinstance(value, Fraction) else Fraction(str(value))
    if frac.denominator == 1:
        return str(frac.numerator)
    return f"{float(frac):g}"


def _unit_for(unknown: str) -> str:
    return {"current": "A", "voltage": "V", "resistance": "Ω"}[unknown]


def _make_circuit(voltage_v: int, resistance_ohm: int, unknown: str, label: str) -> Circuit:
    current = float(Fraction(voltage_v, resistance_ohm))
    return Circuit(
        voltage_v=voltage_v,
        current_a=current,
        resistance_ohm=resistance_ohm,
        unknown=unknown,  # type: ignore[arg-type]
        constant_temperature=True,
        circuit_label=label,
    )


def _circuit_fp(s: Circuit) -> str:
    key = {
        "kind": "circuit",
        "voltage_v": s.voltage_v,
        "current_a": str(Fraction(str(s.current_a))),
        "resistance_ohm": s.resistance_ohm,
        "unknown": s.unknown,
        "constant_temperature": s.constant_temperature,
    }
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()[:16]


def _ohm_scientific_key(s: Circuit) -> tuple:
    return (
        s.voltage_v,
        str(Fraction(str(s.current_a))),
        s.resistance_ohm,
        s.unknown,
        s.constant_temperature,
    )


def _ohm_canonical_expected(s: Circuit) -> str | None:
    pred = s.prediction()
    if pred is None:
        return None
    v = s.voltage_v
    r = s.resistance_ohm
    i_str = _fmt_num(Fraction(v, r))
    if s.unknown == "current":
        sign = "+" if Fraction(v, r) > 0 else ""
        return f"At constant temperature, I = V / R = {v} V / {r} Ω = {sign}{i_str} A."
    if s.unknown == "voltage":
        sign = "+" if v > 0 else ""
        return f"At constant temperature, V = I × R = {i_str} A × {r} Ω = {sign}{v} V."
    return f"At constant temperature, R = V / I = {v} V / {i_str} A = {r} Ω."


def _ohm_canonical_prompt(s: Circuit) -> str:
    label = s.circuit_label
    i_str = _fmt_num(Fraction(s.voltage_v, s.resistance_ohm))
    if s.unknown == "current":
        return (
            f"In {label}, a {s.voltage_v} V source is connected across a {s.resistance_ohm} Ω resistor "
            "at constant temperature. What is the signed current through the resistor, and why?"
        )
    if s.unknown == "voltage":
        return (
            f"In {label}, a current of {i_str} A flows through a {s.resistance_ohm} Ω resistor "
            "at constant temperature. What is the signed voltage across the resistor, and why?"
        )
    return (
        f"In {label}, a {s.voltage_v} V source drives a current of {i_str} A through an ohmic resistor "
        "at constant temperature. What is its resistance in ohms, and why?"
    )


def _ohm_pair() -> Pair:
    page = CANDIDATE_DEMOS["ohms_law"].pages[0]
    scen = _make_circuit(12, 4, "current", "Circuit A")
    return Pair(
        scenario=scen,
        concept="ohms_law",
        application=_ohm_canonical_prompt(scen),
        terminology="Which law states that at constant temperature, current through an ohmic resistor is directly proportional to voltage? A) Hooke's law B) Ohm's law C) Conservation of energy",
        expected_application=_ohm_canonical_expected(scen) or "",
        term="Ohm's law",
        variants=["Ohm's law", "Ohms law", "ohm's law"],
        misconceptions={
            "multiplied_vr": "Multiplied voltage by resistance instead of dividing.",
            "inverted_ratio": "Divided resistance by voltage instead of voltage by resistance.",
        },
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=page.text,
    )


def _ohm_localized_application(language: str, s: Circuit | None = None) -> str:
    s = s or _make_circuit(12, 4, "current", "Circuit A")
    v, r = s.voltage_v, s.resistance_ohm
    i = _fmt_num(Fraction(v, r))
    if s.unknown == "current":
        hi = f"{v} V का स्रोत {r} Ω के प्रतिरोधक से जुड़ा है। प्रतिरोधक में दिशा सहित धारा (A) कितनी होगी और क्यों?"
        mix = f"{v} V source {r} Ω resistor se juda hai. Resistor mein signed current (A) kitna hoga aur kyun?"
    elif s.unknown == "voltage":
        hi = f"{r} Ω के प्रतिरोधक में {i} A धारा बहती है। सिरों के बीच चिह्न सहित वोल्टता कितनी होगी और क्यों?"
        mix = f"{r} Ω resistor mein {i} A current hai. Signed voltage kitna hoga aur kyun?"
    else:
        hi = f"{v} V के स्रोत से ओमीय प्रतिरोधक में {i} A धारा बहती है। प्रतिरोध कितने ओम है और क्यों?"
        mix = f"{v} V source se ohmic resistor mein {i} A current hai. Resistance kitne ohms hai aur kyun?"
    return _local(language, _ohm_canonical_prompt(s),
                  f"{s.circuit_label} में स्थिर तापमान पर {hi}",
                  f"{s.circuit_label} mein constant temperature par {mix}")


def _ohm_clarification_terminology(language: str, _evidence: Any) -> str:
    return _local(
        language,
        "Which single English law name describes V = I × R at constant temperature?",
        "स्थिर तापमान पर V = I × R बताने वाले एक अंग्रेज़ी नियम का नाम क्या है?",
        "Constant temperature par V = I × R batane wale ek English law ka naam kya hai?",
    )


def _ohm_clarification_application(language: str, status: str) -> str:
    if status == "contradictory":
        return _local(
            language,
            "Give one final value with its unit (V, A, or Ω) and explain which form of Ohm's law you used.",
            "इकाई (V, A, या Ω) सहित एक अंतिम मान दें और बताएँ कि आपने किस सूत्र का उपयोग किया।",
            "Unit (V, A, ya Ω) ke saath ek final value dein aur batayein kaunsa formula use kiya.",
        )
    return _local(
        language,
        "State your answer with units and show how you connected V, I, and R.",
        "इकाई सहित अपना उत्तर लिखें और दिखाएँ कि आपने V, I और R को कैसे जोड़ा।",
        "Units ke saath apna answer likhein aur dikhayein V, I aur R ko kaise connect kiya.",
    )


def _ohm_passage(quote: str, applied: bool) -> str | None:
    if applied:
        return quote
    return quote


def _ohm_rule_context(_quote: str) -> str | None:
    return "At constant temperature, V = I × R, I = V / R, R = V / I. Polarity sets the sign of V and I; resistance R is always positive."


_OHM_CORRECTION_RE = re.compile(
    r"\b(?:actually|instead|correction|rather|sorry|wait|balki)\b|बल्कि|असल में|माफ़|माफ",
    re.I,
)
_OHM_HYPOTHETICAL_RE = re.compile(
    r"\b(?:if|suppose|assume|imagine|what\s+if|agar|maan\s+lo|yadi)\b|अगर|यदि|मान\s+लो",
    re.I,
)
_CONST_TEMP_RE = re.compile(
    r"\b(?:constant|same|fixed|unchanged)\s+temp(?:erature)?\b|"
    r"\btemp(?:erature)?\s+(?:(?:is|remains|stays)\s+)?(?:constant|fixed|unchanged)\b|"
    r"(?<!\w)(?:स्थिर|समान)\s+तापमान|तापमान\s+स्थिर", re.I
)
_OHM_VALUE_RE = re.compile(
    r"(?<![\w./+\-])(?<!\d,)([+-]?(?:[0-9]{1,24}(?:\.[0-9]{1,24})?|\.[0-9]{1,24})"
    r"(?:[eE][+-]?[0-9]{1,2})?)\s*"
    r"([kmMμµu]?)((?i:amp(?:ere)?s?|A|volts?|V|ohms?|Ω|watts?|W))(?![\w/])"
)
_SI_PREFIX_SCALE: dict[str, Fraction] = {
    "": Fraction(1),
    "k": Fraction(1000),
    "M": Fraction(1_000_000),
    "m": Fraction(1, 1000),
    "μ": Fraction(1, 1_000_000),
    "µ": Fraction(1, 1_000_000),
    "u": Fraction(1, 1_000_000),
}


def _parse_ohm_value(raw: str | None) -> tuple[Fraction | None, str | None]:
    if not raw:
        return None, None
    norm = raw.translate(_DEVANAGARI_DIGITS).replace("−", "-").strip()
    match = _OHM_VALUE_RE.fullmatch(norm.removesuffix("."))
    return _match_to_ohm_value(match) if match else (None, None)


def _match_to_ohm_value(match: re.Match[str]) -> tuple[Fraction, str]:
    number, prefix, symbol = match.groups()
    unit = {"a": "A", "v": "V", "w": "W", "ω": "Ω", "o": "Ω"}[symbol[0].lower()]
    return Fraction(number) * _SI_PREFIX_SCALE[prefix], unit


def _quantities(text: str) -> Iterable[tuple[Fraction, str]]:
    norm = text.translate(_DEVANAGARI_DIGITS).replace("−", "-")
    for match in _OHM_VALUE_RE.finditer(norm):
        yield _match_to_ohm_value(match)


def _active_values(body: str, target_unit: str) -> set[Fraction]:
    active = _OHM_CORRECTION_RE.split(body)[-1]
    values, denied = set(), set()
    for sentence in re.split(r"\.(?!\d)|[;!।\n]+|(?<=\?)", active):
        if _OHM_HYPOTHETICAL_RE.search(sentence):
            continue
        if re.search(r"\b(?:or|either|maybe|not sure|ya)\b|(?:^|\s)या\s|शायद", sentence, re.I):
            if any(unit == target_unit for _, unit in _quantities(sentence)):
                return set()
            continue
        for clause, negated in claims(sentence):
            destination = denied if negated else values
            destination.update(value for value, unit in _quantities(clause) if unit == target_unit)
    return set() if values & denied else values


def _ohm_verify(scenario: Circuit, obs: Any, text: str | None) -> ScenarioVerdict:
    pred_str = scenario.prediction()
    if pred_str is None:
        return ScenarioVerdict(override="ambiguous", reason="INVALID_SCENARIO")
    expected_val = Fraction(pred_str)
    expected_unit = _unit_for(scenario.unknown)

    answer = obs.student_answer_span or ""
    body = text or answer
    if re.search(r"\b(?:or|either|both|not sure|maybe)\b|(?:^|\s)या\s|दोनों|शायद", answer, re.I):
        return ScenarioVerdict(override="ambiguous", reason="UNCERTAIN_SPAN")

    val, unit = _parse_ohm_value(obs.prediction)
    span_val, span_unit = _parse_ohm_value(answer)
    if val is None or unit is None:
        bare = (obs.prediction or "").translate(_DEVANAGARI_DIGITS).replace("−", "-").strip()
        if not re.fullmatch(r"[+-]?\d{1,24}(?:\.\d{1,24})?", bare):
            return ScenarioVerdict(override="ambiguous", reason="PREDICTION_PARSE")
        if span_val is None:
            return ScenarioVerdict(override="ambiguous", reason="MISSING_UNIT")
        if span_unit != expected_unit or re.search(re.escape(answer.strip()) + r"(?:[^\s.,;!।]|\s+[/^²³⁻⁺])", body):
            return ScenarioVerdict(override="ambiguous", reason="UNIT_CONFLICT")
        val = Fraction(bare)
        if val != span_val:
            reason = "SIGN_CONFLICT" if val == -span_val else "SPAN_CONFLICT"
            return ScenarioVerdict(override="ambiguous", reason=reason)
        # A copied substring alone cannot establish the unit or sign of the active claim.
        unit = span_unit
    if span_val is not None and span_unit is not None and (span_val != val or span_unit != unit):
        reason = "SIGN_CONFLICT" if val == -span_val else "SPAN_CONFLICT"
        return ScenarioVerdict(override="contradictory", reason="UNIT_CONFLICT" if span_unit != unit else reason)

    # Wrong unit (e.g. W instead of A, V instead of A) is never correct.
    if unit != expected_unit:
        return ScenarioVerdict(override="contradictory" if unit == "W" else None, correct=False, reason="UNIT_CONFLICT")

    active_vals = _active_values(body, expected_unit)
    if not active_vals:
        return ScenarioVerdict(override="ambiguous", reason="NO_ACTIVE_QUANTITY")
    if active_vals != {val}:
        return ScenarioVerdict(override="contradictory", reason="COMPETING_CLAIMS")
    return ScenarioVerdict(correct=val == expected_val,
                           reason="SIGN_CONFLICT" if val and val == -expected_val else None)


def _ohm_leak(text: str, s: Circuit) -> bool:
    pred = s.prediction()
    if pred is None:
        return False
    expected = Fraction(pred), _unit_for(s.unknown)
    return any(expected in _quantities(clause) for clause in assertions(text))


def _ohm_entity_patterns(s: Circuit) -> Iterable[str]:
    pats: list[str] = [rf"(?<!\w){re.escape(s.circuit_label)}(?!\w)"]
    if s.unknown != "voltage":
        pats.append(rf"(?<![\d\-]){s.voltage_v}\s*V\b")
    if s.unknown != "resistance":
        pats.append(rf"(?<!\d){s.resistance_ohm}\s*(?:Ω|ohms?)")
    if s.unknown != "current":
        i_str = _fmt_num(Fraction(s.voltage_v, s.resistance_ohm))
        pats.append(rf"(?<![\d\-]){re.escape(i_str)}\s*A\b")
    return tuple(pats)


def _ohm_associations_ok(text: str, s: Circuit) -> bool:
    norm = text.translate(_DEVANAGARI_DIGITS).replace("−", "-")
    if not re.search(rf"(?<!\w){re.escape(s.circuit_label)}(?!\w)", norm, re.I):
        return False
    if s.constant_temperature:
        # Every mention must affirm the condition, even when a second clause contradicts it.
        mentions = re.findall(r"\btemp(?:erature)?\b|तापमान", norm, re.I)
        if not mentions or len(_CONST_TEMP_RE.findall(norm)) != len(mentions):
            return False
        for sentence in re.split(r"\.(?!\d)|[;!?।\n]+", norm):
            if _CONST_TEMP_RE.search(sentence) and (
                NEGATED.search(sentence)
                or re.search(r"\b(?:vary\w*|varies|changing|changes|unstable|without)\b|अस्थिर|बदल", sentence, re.I)
            ):
                return False
    given = set(_quantities(norm))
    quantities = {"voltage": s.voltage_v, "resistance": s.resistance_ohm,
                  "current": Fraction(_fmt_num(Fraction(s.voltage_v, s.resistance_ohm)))}
    return all((value, _unit_for(key)) in given for key, value in quantities.items() if key != s.unknown)


def _ohm_validated_application(pair: Pair) -> str:
    s = pair.scenario
    if not isinstance(s, Circuit):
        raise Problem(422, "Invalid Ohm's law scenario", kind=FailureKind.SEMANTIC)
    pred = s.prediction()
    if pred is None:
        raise Problem(422, "Inconsistent or non-ohmic circuit scenario", kind=FailureKind.SEMANTIC)
    if not _ohm_associations_ok(pair.application, s):
        raise Problem(422, "Circuit prompt quantities or units mismatch", kind=FailureKind.SEMANTIC)
    if _ohm_leak(pair.application, s):
        raise Problem(422, "Circuit prompt leaks the requested answer", kind=FailureKind.SEMANTIC)
    # Validate raw expected_application signed numeric value and unit before canonicalizing.
    rhs = pair.expected_application.split("=")[-1] if "=" in pair.expected_application else pair.expected_application
    raw_val, raw_unit = _parse_ohm_value(rhs)
    expected_unit = _unit_for(s.unknown)
    if raw_val is None or raw_unit != expected_unit or raw_val != Fraction(pred):
        raise Problem(422, "Circuit expected answer or unit mismatch", kind=FailureKind.SEMANTIC)
    return _ohm_canonical_prompt(s)


def _ohm_excerpts(text: str) -> dict[str, str]:
    return {
        "rule": text,
        "example": text,
        "terms": text,
    }


def _ohm_focus_prompts(language: str, scenario: Circuit | None = None) -> dict[str, str]:
    s = scenario or _make_circuit(12, 4, "current", "Circuit A")
    return {
        "multiplied_vr": _local(
            language,
            f"Ohm's law is V = I × R, so solving for current divides: I = V / R ({s.voltage_v} / {s.resistance_ohm}), not {s.voltage_v} × {s.resistance_ohm}.",
            f"ओम का नियम V = I × R है, इसलिए धारा के लिए भाग देते हैं: I = V / R ({s.voltage_v} / {s.resistance_ohm}), गुणा नहीं।",
            f"Ohm's law V = I × R hai, isliye current ke liye divide karte hain: I = V / R ({s.voltage_v} / {s.resistance_ohm}), multiply nahi.",
        ),
        "inverted_ratio": _local(
            language,
            "Check the ratio carefully. Higher resistance reduces current, so current is V / R rather than R / V.",
            "अनुपात ध्यान से देखें। अधिक प्रतिरोध से धारा घटती है, इसलिए धारा V / R है, R / V नहीं।",
            "Ratio dhyan se dekhein. Zyada resistance se current kam hota hai, isliye I = V / R hai, R / V nahi.",
        ),
    }


def _ohm_reflection(language: str, scenario: Circuit | None = None) -> str:
    s = scenario or _make_circuit(12, 4, "current", "Circuit A")
    return _local(
        language,
        f"If the resistance doubled to {s.resistance_ohm * 2} Ω at the same voltage, how would the current change?",
        f"यदि समान वोल्टता पर प्रतिरोध दोगुना होकर {s.resistance_ohm * 2} Ω हो जाए, तो धारा कैसे बदलेगी?",
        f"Agar same voltage par resistance double hokar {s.resistance_ohm * 2} Ω ho jaye, toh current kaise badlega?",
    )


def _ohm_term_text(language: str) -> str:
    return _local(
        language,
        "The English name for the proportionality V = I × R at constant temperature is Ohm's law.",
        "स्थिर तापमान पर V = I × R के संबंध का अंग्रेज़ी नाम Ohm's law है।",
        "Constant temperature par V = I × R relation ka English naam Ohm's law hai.",
    )


def _ohm_contrasts(language: str) -> dict[str, str]:
    return {
        "power": _local(
            language,
            "Power is measured in watts (W), not amperes (A).",
            "शक्ति वाट (W) में मापी जाती है, ऐम्पियर (A) में नहीं।",
            "Power watts (W) mein measure hoti hai, amperes (A) mein nahi.",
        ),
    }


def _ohm_rule(language: str) -> str:
    return _local(
        language,
        "At constant temperature, V = I × R (so I = V / R and R = V / I).",
        "स्थिर तापमान पर V = I × R (अर्थात I = V / R और R = V / I)।",
        "Constant temperature par V = I × R (yaani I = V / R aur R = V / I).",
    )


def _ohm_extension(language: str, scenario: Circuit | None = None) -> str:
    s = scenario or _make_circuit(12, 4, "current", "Circuit A")
    return _local(
        language,
        f"Reverse the battery polarity in {s.circuit_label}. Predict the new signed current and explain.",
        f"{s.circuit_label} में बैटरी की ध्रुवता उलट दें। नई दिशा सहित धारा बताएँ और कारण लिखें।",
        f"{s.circuit_label} mein battery ki polarity reverse karein. Naya signed current batayein aur explain karein.",
    )


def _ohm_diagram(scenario: Circuit) -> CircuitDiagram:
    return CircuitDiagram(scenario=scenario)


def _ohm_blocks(
    mode: str, language: str, setting: str, scenario: Circuit | None = None
) -> tuple[list[tuple[str, str, str, str | None]], dict[str, Any]]:
    s = scenario or _make_circuit(12, 4, "current", "Circuit A")
    i_str = _fmt_num(Fraction(s.voltage_v, s.resistance_ohm))
    pred = s.prediction() or i_str
    unit = _unit_for(s.unknown)
    tr = lambda *args: _local(language, *args)
    if mode == "story":
        return (
            [
                (
                    setting
                    + tr(
                        f", Meera tests {s.circuit_label} at constant temperature using a {s.resistance_ohm} Ω resistor.",
                        f" में मीरा स्थिर तापमान पर {s.resistance_ohm} Ω प्रतिरोधक के साथ {s.circuit_label} की जाँच करती है।",
                        f" mein Meera constant temperature par {s.resistance_ohm} Ω resistor ke saath {s.circuit_label} test karti hai.",
                    ),
                    "example",
                    "illustration",
                    None,
                ),
                (
                    tr(
                        f"Using Ohm's law V = I × R, she rearranges for the {s.unknown} instead of multiplying blindly.",
                        f"ओम के नियम V = I × R से वह सीधे गुणा करने के बजाय {s.unknown} के लिए सूत्र बदलती है।",
                        f"Ohm's law V = I × R se woh bina soche multiply karne ke bajaye {s.unknown} ke liye formula rearrange karti hai.",
                    ),
                    "rule",
                    "fact",
                    None,
                ),
                (
                    tr(
                        f"Her meter confirms {pred} {unit}.",
                        f"मीटर {pred} {unit} दिखाता है।",
                        f"Meter {pred} {unit} confirm karta hai.",
                    ),
                    "rule example",
                    "worked",
                    None,
                ),
            ],
            {},
        )
    if mode == "visual":
        return (
            [
                (
                    tr(
                        "The battery sets the voltage polarity and the arrow marks current direction around the loop.",
                        "बैटरी वोल्टता की ध्रुवता तय करती है और तीर परिपथ में धारा की दिशा दिखाता है।",
                        "Battery voltage ki polarity set karti hai aur arrow loop mein current direction dikhata hai.",
                    ),
                    "example",
                    "illustration",
                    None,
                ),
                (
                    tr(
                        "The zig-zag resistor opposes current at constant temperature.",
                        "ज़िग-ज़ैग प्रतिरोधक स्थिर तापमान पर धारा का विरोध करता है।",
                        "Zig-zag resistor constant temperature par current ka virodh karta hai.",
                    ),
                    "rule",
                    "fact",
                    None,
                ),
            ],
            {"diagram": True},
        )
    return (
        [
            (
                tr(
                    "Step 1: List the known values with units and check constant temperature.",
                    "चरण 1: ज्ञात मान इकाई सहित लिखें और स्थिर तापमान जाँचें।",
                    "Step 1: Known values units ke saath likhein aur constant temperature check karein.",
                ),
                "rule",
                "fact",
                None,
            ),
            (
                tr(
                    "Step 2: Apply V = I × R rearranged for the unknown quantity.",
                    "चरण 2: अज्ञात राशि के लिए V = I × R का उचित रूप लगाएँ।",
                    "Step 2: Unknown quantity ke liye V = I × R ko rearrange karein.",
                ),
                "rule",
                "fact",
                None,
            ),
            (
                tr(
                    f"Step 3: Compute and attach the correct unit: {pred} {unit}.",
                    f"चरण 3: गणना करें और सही इकाई लिखें: {pred} {unit}।",
                    f"Step 3: Calculate karein aur sahi unit lagayein: {pred} {unit}.",
                ),
                "rule example",
                "worked",
                None,
            ),
        ],
        {},
    )


def _ohm_transfer(pair: Pair, language: str) -> Pair:
    scen = _make_circuit(18, 6, "current", "Circuit B")
    if isinstance(pair.scenario, Circuit) and _circuit_fp(pair.scenario) == _circuit_fp(scen):
        scen = _make_circuit(24, 8, "current", "Circuit E")
    prompt = _local(
        language,
        _ohm_canonical_prompt(scen),
        f"{scen.circuit_label} में स्थिर तापमान पर {scen.voltage_v} V स्रोत {scen.resistance_ohm} Ω प्रतिरोधक से जुड़ा है। दिशा सहित धारा (A) कितनी होगी और क्यों?",
        f"{scen.circuit_label} mein constant temperature par {scen.voltage_v} V source {scen.resistance_ohm} Ω resistor se juda hai. Signed current (A) kitna hoga aur kyun?",
    )
    return pair.model_copy(
        update={
            "scenario": scen,
            "application": prompt,
            "expected_application": _ohm_canonical_expected(scen) or "",
        }
    )


def _ohm_offline_transfer(scenario: Circuit, answer: str) -> tuple[str, str | None] | None:
    pred = scenario.prediction()
    if pred is None:
        return None
    values = _active_values(answer, _unit_for(scenario.unknown))
    if len(values) != 1:
        return ("ambiguous", None)
    val = values.pop()
    if val == Fraction(pred):
        return ("correct", None)
    if scenario.unknown == "current" and val == Fraction(scenario.voltage_v * scenario.resistance_ohm):
        return ("incorrect", "multiplied_vr")
    if scenario.unknown == "current" and scenario.voltage_v and val == Fraction(scenario.resistance_ohm, scenario.voltage_v):
        return ("incorrect", "inverted_ratio")
    return ("incorrect", None)


_CIRCUIT_CURSOR = 0


def _ohm_sample_scenario(
    exclude_fingerprints: Iterable[str] = (),
    *,
    advance: bool = False,
) -> Circuit:
    global _CIRCUIT_CURSOR
    from .questions import scenario_fingerprint

    excluded = set(exclude_fingerprints)
    total = len(_CIRCUIT_POOL)
    start = _CIRCUIT_CURSOR
    for i in range(total):
        v, r, unk, label = _CIRCUIT_POOL[(start + i) % total]
        cand = _make_circuit(v, r, unk, label)
        if _circuit_fp(cand) not in excluded and scenario_fingerprint(cand) not in excluded:
            if advance:
                _CIRCUIT_CURSOR = (start + i + 1) % total
            return cand
    raise Problem(
        422,
        "No unused Ohm's law scenarios remain in the bounded pool",
        code="scenario_exhausted",
        kind=FailureKind.SEMANTIC,
    )


def build_ohms_law_adapter() -> ConceptAdapter:
    """Build the inactive candidate Ohm's Law ConceptAdapter."""
    return ConceptAdapter(
        concept_id="ohms_law",
        subject="physics",
        title="Physics",
        document=CANDIDATE_DEMOS["ohms_law"],
        scenario_type=Circuit,
        scientific_key=_ohm_scientific_key,
        entity_patterns=_ohm_entity_patterns,
        associations_ok=_ohm_associations_ok,
        leaks_prediction=_ohm_leak,
        generation_rules=(
            "Use V = I × R at constant temperature with exact units (V, A, Ω). "
            "Include circuit_label and never leak the unknown value in the prompt."
        ),
        misconception_ids=("multiplied_vr", "inverted_ratio"),
        diagram_kind="circuit",
        build_predefined_pair=_ohm_pair,
        localized_application=_ohm_localized_application,
        scenario_application=_ohm_localized_application,
        clarification_terminology=_ohm_clarification_terminology,
        clarification_application=_ohm_clarification_application,
        passage_excerpt=_ohm_passage,
        rule_context=_ohm_rule_context,
        verify_verdict=_ohm_verify,
        lesson_excerpts=_ohm_excerpts,
        focus_prompts=_ohm_focus_prompts,
        reflection_prompt=_ohm_reflection,
        term_lesson_text=_ohm_term_text,
        term_contrasts=_ohm_contrasts,
        rule_summary=_ohm_rule,
        extension_exercise=_ohm_extension,
        build_diagram=_ohm_diagram,
        build_lesson_blocks=_ohm_blocks,
        build_transfer_pair=_ohm_transfer,
        offline_transfer_verdict=_ohm_offline_transfer,
        validated_application=_ohm_validated_application,
        canonical_expected_application=_ohm_canonical_expected,
        sample_scenario=_ohm_sample_scenario,
        misconception_aliases={
            "multiply_voltage_resistance": "multiplied_vr",
            "reversed_ohms_ratio": "inverted_ratio",
        },
    )
