"""Typed ConceptAdapter registry for subject-specific assessment and teaching logic.

Active adapters migrate the verified osmosis (Biology) and derivative (Mathematics)
flows with zero behavior change. Future Phase 5D subjects are registered as
typed extension-point descriptors in ``PLANNED_CONCEPTS`` only.
"""
from dataclasses import dataclass, field
from hashlib import sha256
import json
import os
import re
from fractions import Fraction
from typing import Any, Callable, Iterable, Literal, get_args

from .content import BIO, DEMOS, MATH
from .diagrams import CircuitDiagram, Membrane, StoichiometryDiagram, Tangent
from .materials import Document, FailureKind, Problem
from .questions import Circuit, Gradient, Motion, Pair, RUBRIC, Reaction, scenario_fingerprint
from .synthetic import PACKS

SubjectArea = Literal[
    "biology",
    "mathematics",
    "physics",
    "chemistry",
    "computer_science",
    "economics",
]

_NUMBER = r"[+-]?\d{1,12}(?:\.\d{1,8})?"
_SPEED = r"m\s*(?:/\s*s|s(?:⁻¹|\^-1|-1))"
_CORRECTION = re.compile(
    r"(?:\b(?:correction|i meant|i mean|actually|sudhar)\b|सुधार|मेरा मतलब)\s*[:,]?\s*",
    re.I,
)


def _local(language: str, en: Any, hi: Any, hinglish: Any) -> Any:
    return (en, hi, hinglish)[("en", "hi", "hinglish").index(language)]


def _destination(raw: str, labels: list[str]) -> str | None:
    """Match a complete destination or route, never a substring of a claim."""
    value = " ".join(raw.strip(" .।!").split()).casefold()
    if value == "none":
        return "none"
    for end in labels:
        name = end.casefold()
        if value in {
            name,
            f"to {name}",
            f"toward {name}",
            f"towards {name}",
            f"{name} की ओर",
            f"{name} की तरफ",
            f"{name} में",
            f"{name} ki taraf",
            f"{name} ki or",
            f"{name} ki aur",
        }:
            return end
        for start in labels:
            if start != end and re.fullmatch(
                re.escape(start.casefold()) + r"(?:\s+(?:to|से|se)\s+|\s*(?:→|->)\s*)" + re.escape(name),
                value,
            ):
                return end
    return None


def _number(raw: str) -> Fraction | None:
    """Bounded signed decimal or a single exact numeric ratio."""
    match = re.fullmatch(rf"({_NUMBER})(?:\s*/\s*({_NUMBER}))?", raw.strip())
    if match:
        denominator = Fraction(match[2] or "1")
        if denominator:
            return Fraction(match[1]) / denominator
    return None


def _velocity(raw: str) -> Fraction | None:
    literal = raw.replace("−", "-").strip().rstrip(".।!")
    literal = re.sub(rf"\s*{_SPEED}$", "", literal)
    parts = literal.split("=")
    if parts[0].strip().casefold() in {"v", "velocity", "वेग", "veg"}:
        parts = parts[1:]
    if not 1 <= len(parts) <= 3:
        return None
    result = _number(parts[-1])
    if result is not None and all(_number(part) == result for part in parts[:-1]):
        return result
    return None


def _motion_conflict(text: str, span: str, literal: Fraction) -> str | None:
    active = _CORRECTION.split(text)[-1].replace("−", "-")
    if not active.strip() or span.replace("−", "-") not in active:
        return "STALE_SPAN"
    denied = r"(?:not|never|nahin?|नहीं|नही)"
    quantity = rf"{_NUMBER}(?:\s*/\s*{_NUMBER})?"
    for match in re.finditer(rf"(?<![\w./])({quantity})\s*({_SPEED})?(?![\d/])", active):
        if not match[2] and _number(match[1]) != literal:
            continue
        if (
            re.search(rf"(?<!\w){denied}\s+$", active[: match.start()], re.I)
            or re.match(rf"\s*{denied}(?!\w)", active[match.end() :], re.I)
        ):
            return "NEGATED"
    if re.search(rf"{_NUMBER}\s*(?:km/h|mph|m/s(?:²|\^?2)|cm/s)\b", active):
        return "UNIT_CONFLICT"
    values = re.findall(rf"(?<![\d./])({_NUMBER}(?:\s*/\s*{_NUMBER})?)\s*{_SPEED}(?![\w/])", active)
    values.extend(
        re.findall(
            rf"\b(?:v|velocity|veg|वेग)\s*(?:is|=|:)\s*({_NUMBER})(?=\s*(?:$|[,;।!]|[.](?:$|\s)|or\b|but\b))",
            active,
            re.I,
        )
    )
    return "COMPETING_CLAIMS" if any(_number(v) != literal for v in values) else None


@dataclass(frozen=True)
class ScenarioVerdict:
    """Outcome of adapter-specific scenario verification."""

    override: Literal["ambiguous", "contradictory"] | None = None
    correct: bool | None = None
    reason: str | None = None
    requires_single_turn: bool = False


@dataclass(frozen=True)
class PlannedConcept:
    """Typed extension-point descriptor for future Phase 5D subject adapters."""

    concept_id: str
    subject: SubjectArea
    title: str
    scenario_model: str
    diagram_kind: str
    core_misconceptions: tuple[str, ...]
    status: Literal["planned"] = "planned"


@dataclass(frozen=True)
class ConceptAdapter:
    """Complete subject-specific contract for a verified diagnostic concept."""

    concept_id: str
    subject: SubjectArea
    title: str
    document: Document
    scenario_type: type[Gradient] | type[Motion] | type[Circuit] | type[Reaction]
    misconception_ids: tuple[str, ...]
    diagram_kind: str | None
    build_predefined_pair: Callable[[], Pair]
    localized_application: Callable[[str], str]
    clarification_terminology: Callable[[str, Any], str]
    clarification_application: Callable[[str, str], str]
    passage_excerpt: Callable[[str, bool], str | None]
    rule_context: Callable[[str], str | None]
    verify_verdict: Callable[[Any, Any, str | None], ScenarioVerdict]
    lesson_excerpts: Callable[[str], dict[str, str]]
    focus_prompts: Callable[..., dict[str, str]]
    reflection_prompt: Callable[..., str]
    term_lesson_text: Callable[[str], str]
    term_contrasts: Callable[[str], dict[str, str]]
    rule_summary: Callable[[str], str]
    extension_exercise: Callable[..., str]
    build_diagram: Callable[[Any], Membrane | Tangent | CircuitDiagram | StoichiometryDiagram]
    build_lesson_blocks: Callable[..., tuple[list[tuple[str, str, str, str | None]], dict[str, Any]]]
    build_transfer_pair: Callable[[Pair, str], Pair]
    offline_transfer_verdict: Callable[[Any, str], tuple[str, str | None] | None]
    validated_application: Callable[[Pair], str]
    canonical_expected_application: Callable[[Any], str | None]
    sample_scenario: Callable[..., Gradient | Motion | Circuit | Reaction]
    scientific_key: Callable[[Any], tuple]
    entity_patterns: Callable[[Any], Iterable[str]]
    associations_ok: Callable[[str, Any], bool]
    leaks_prediction: Callable[[str, Any], bool]
    generation_rules: str
    misconception_aliases: dict[str, str] = field(default_factory=dict)
    scenario_application: Callable[[str, Any], str] | None = None


# --- Osmosis (Biology) ---


def _osmosis_pair() -> Pair:
    pack = PACKS["osmosis"]
    page = DEMOS["osmosis"].pages[0]
    return Pair(
        scenario=Gradient(
            concentrations={"A": 1, "B": 5},
            water_passes=True,
            solute_passes=False,
            equal_pressure=True,
        ),
        concept="osmosis",
        application=pack.application_prompt,
        terminology=pack.terminology_prompt.replace("condensation", "filtration"),
        expected_application="A to B because B has more sugar.",
        term="osmosis",
        variants=["osmosis", "osmozis", "ऑस्मोसिस"],
        misconceptions={
            "reversed_gradient": "Water moves to lower sugar",
            "solute_crosses": "Sugar crosses the membrane",
        },
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=page.text,
    )


def _osmosis_localized_application(language: str) -> str:
    return {
        "hi": "समान दबाव पर एक झिल्ली से केवल पानी गुजर सकता है। A में 1% और B में 5% चीनी है। पानी का शुद्ध बहाव किस दिशा में होगा और क्यों?",
        "hinglish": "Equal pressure par membrane se sirf paani guzar sakta hai. A mein 1% aur B mein 5% sugar hai. Paani ka net flow kis taraf hoga aur kyun?",
    }[language]


def _osmosis_clarification_terminology(language: str, evidence: Any) -> str:
    return {
        "hi": "इस स्थिति में पानी की गति को अंग्रेज़ी में क्या कहते हैं?",
        "hinglish": "Is situation mein paani ki movement ka English term kya hai?",
    }.get(language, "What English term names the water movement in this scenario?")


def _osmosis_clarification_application(language: str, status: str) -> str:
    if status == "contradictory":
        return {
            "hi": "पानी के शुद्ध बहाव के बारे में आपका अंतिम अनुमान क्या है? कारण बताएं।",
            "hinglish": "Net water flow ke liye aapki final prediction kya hai? Reason batayein.",
        }.get(language, "What is your final prediction for net water flow? Explain your choice.")
    return {
        "hi": "पानी के शुद्ध बहाव के बारे में आपका अनुमान क्या है और क्यों?",
        "hinglish": "Net water flow ke baare mein aapki prediction kya hai aur kyun?",
    }.get(language, "What do you predict for net water flow, and why?")


def _osmosis_passage(quote: str, applied: bool) -> str | None:
    if quote == BIO:
        return BIO[BIO.index("A selectively") : BIO.index("For example")].strip()
    return None


_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def _osmosis_stated_concentration_conflict(body: str, concentrations: dict[str, int]) -> bool:
    """Detect explicit learner concentration claims that contradict typed Gradient values."""
    norm = body.translate(_DEVANAGARI_DIGITS)
    norm = re.sub(r"([0-9]+)\s*(?:%|percent\b|प्रतिशत)", r"\1%", norm, flags=re.I)
    for label, expected_pct in concentrations.items():
        disp = _display_side(label)
        aliases = {re.escape(label), re.escape(disp)}
        label_pat = "(?:" + "|".join(sorted(aliases, key=len, reverse=True)) + ")"
        # Match explicit label -> percentage binding such as:
        # "Beaker Q (2%)", "Beaker Q has 2%", "Beaker Q mein 2%", "Beaker Q में 2%"
        pat = re.compile(
            rf"(?<!\w){label_pat}\s*(?:\(\s*|\s+(?:has|have|is|=|में|mein|me)\s+|\s*[:\-]\s*|\s+)([0-9]+)%",
            re.I,
        )
        for match in pat.finditer(norm):
            if int(match.group(1)) != expected_pct:
                return True
    return False


_OSMOSIS_CORRECTION_RE = re.compile(
    r"\b(?:actually|instead|correction|rather|sorry|wait|balki)\b|बल्कि|असल में|माफ़|माफ",
    re.I,
)
_OSMOSIS_HYPOTHETICAL_RE = re.compile(
    r"\b(?:if|suppose|assume|imagine|what\s+if|agar|maan\s+lo|yadi)\b|अगर|यदि|मान\s+लो",
    re.I,
)
_OSMOSIS_CLAUSE_NEG_RE = re.compile(
    r"\b(?:not|never|no|doesn't|does\s+not|won't|will\s+not|cannot|can't|nahi|nahin|mat)\b|नहीं|मत",
    re.I,
)


def _osmosis_competing_destination(body: str, labels: list[str], target: str) -> bool:
    """Detect non-negated, non-hypothetical destination claims conflicting with target."""
    if not body or not labels:
        return False
    # If learner explicitly corrected themselves, evaluate only the active final segment.
    active = _OSMOSIS_CORRECTION_RE.split(body)[-1] if _OSMOSIS_CORRECTION_RE.search(body) else body
    aliases_by_label: dict[str, set[str]] = {
        label: {label, _display_side(label)} for label in labels
    }
    alias_to_label: dict[str, str] = {}
    for label, alts in aliases_by_label.items():
        for alt in alts:
            alias_to_label[alt.casefold()] = label
    all_alts = sorted(
        (re.escape(alt) for alts in aliases_by_label.values() for alt in alts),
        key=len,
        reverse=True,
    )
    names = "(?:" + "|".join(all_alts) + ")"
    # Match EN destination-only claims ("flows net towards Beaker P", "goes to P", "moves into P")
    en_dest_re = re.compile(
        rf"\b(?:flows?|moves?|goes?|travels?|passes?|shifts?|crosses?|ends?\s+up)\s+"
        rf"(?:(?:net|mostly|more|water|paani)\s+)*"
        rf"(?:to|toward|towards|into)\s+({names})(?!\w)",
        re.I,
    )
    # Match HI/Hinglish destination-only claims ("Beaker P की ओर जाएगा", "P ki taraf flow/jaega")
    hi_dest_re = re.compile(
        rf"(?<!\w)({names})\s+"
        rf"(?:की\s+ओर|की\s+तरफ|की\s+तरफ़|में|ki\s+taraf|ki\s+or|mein|me|ko)\s+"
        rf"(?:(?:पानी|शुद्ध|भी|water|paani|net|hi|bhi)\s+)*"
        rf"(?:बहेगा|बहता|जाएगा|जाता|जायेगा|move|flow|jaega|jaayega|jata|jaata|bahega|bahta)",
        re.I,
    )
    # Match explicit arrow / from-to routes ("Q to P", "Q से P", "Q -> P")
    route_re = re.compile(rf"(?<!\w)({names})\s*(?:to|से|se|→|->)\s*({names})(?!\w)", re.I)

    clauses = re.split(r"[.;!?।\n]+", active)
    for clause in clauses:
        clause_str = clause.strip()
        if not clause_str:
            continue
        if _OSMOSIS_HYPOTHETICAL_RE.search(clause_str):
            continue
        # Handle negated clauses carefully (avoid treating "water does not go to P" as asserting P)
        if _OSMOSIS_CLAUSE_NEG_RE.search(clause_str):
            continue
        for match in route_re.finditer(clause_str):
            end_label = alias_to_label.get(match.group(2).casefold())
            if end_label is not None and end_label.casefold() != target.casefold():
                return True
        for pat in (en_dest_re, hi_dest_re):
            for match in pat.finditer(clause_str):
                dest_label = alias_to_label.get(match.group(1).casefold())
                if dest_label is not None and dest_label.casefold() != target.casefold():
                    return True
    return False


def _osmosis_verify(scenario: Gradient, obs: Any, text: str | None) -> ScenarioVerdict:
    expected = scenario.prediction()
    if expected is None:
        return ScenarioVerdict(override="ambiguous", reason="INVALID_SCENARIO")
    answer = obs.student_answer_span
    labels = list(scenario.concentrations)
    target = _destination(obs.prediction, labels)
    if target is None:
        return ScenarioVerdict(override="ambiguous", reason="PREDICTION_PARSE")
    span = _destination(answer, labels)
    if span is not None and span != target:
        return ScenarioVerdict(override="contradictory", reason="SPAN_CONFLICT")
    if re.search(r"\b(?:not|never|nahi|nahin|or|either|both)\b|नहीं|(?:^|\s)या\s|दोनों", answer, re.I):
        return ScenarioVerdict(override="ambiguous", reason="UNCERTAIN_SPAN")
    if answer:
        body = text or answer
        if _osmosis_stated_concentration_conflict(body, scenario.concentrations):
            return ScenarioVerdict(override="contradictory", reason="CONCENTRATION_CONFLICT")
        if _osmosis_competing_destination(body, labels, target):
            return ScenarioVerdict(override="contradictory", reason="DESTINATION_CONFLICT")
        names = "|".join(map(re.escape, labels))
        if re.search(rf"\b(?:{names})\s+(?:or|and|या|और|aur)\s+(?:{names})\b", answer, re.I):
            return ScenarioVerdict(override="ambiguous", reason="MULTIPLE_DESTINATIONS")
        if re.search(
            rf"\b(?:not|never)\s+(?:flow\s+)?(?:to|towards?)\s+(?:{names})\b|(?:{names})\s+(?:में |की ओर |ki taraf )?(?:नहीं|nahi[n]?)",
            body,
            re.I,
        ):
            return ScenarioVerdict(override="ambiguous", reason="NEGATED")
    return ScenarioVerdict(correct=target == expected)


def _osmosis_excerpts(text: str) -> dict[str, str]:
    cuts = ["A selectively", "For example", "Evaporation is"]
    offsets = [text.index(k) for k in cuts] + [len(text)]
    return {name: text[a:b].strip() for name, a, b in zip(("rule", "example", "terms"), offsets, offsets[1:])}


def _osmosis_sides(scenario: Gradient | None) -> tuple[str, str, int, int]:
    g = scenario or Gradient(
        concentrations={"A": 1, "B": 5},
        water_passes=True,
        solute_passes=False,
        equal_pressure=True,
    )
    low, high = sorted(g.concentrations, key=g.concentrations.get)
    return low, high, g.concentrations[low], g.concentrations[high]


def _osmosis_focus_prompts(language: str, scenario: Gradient | None = None) -> dict[str, str]:
    return {
        "reversed_gradient": _local(
            language,
            "You chose a direction for the water. A flow toward lower sugar describes only some crossings. The net direction follows the larger flow toward higher sugar.",
            "आपने पानी की दिशा चुनी। कम चीनी की ओर भी पानी जाता है, लेकिन अधिक पानी ज़्यादा चीनी की ओर जाता है। यही शुद्ध दिशा है।",
            "Aapne direction chuni. Kam sugar ki taraf bhi paani jaata hai, lekin zyada paani higher sugar ki taraf jaata hai. Wahi net direction hai.",
        ),
        "solute_crosses": _local(
            language,
            "Check what moves. A difference in sugar concentration cannot make sugar pass a barrier that blocks it.",
            "देखें क्या चलता है। सांद्रता का अंतर चीनी को रोकने वाली झिल्ली से पार नहीं करा सकता।",
            "Kya move karta hai? Concentration alag hone se sugar blocking membrane paar nahi kar sakti.",
        ),
    }


def _display_side(raw: str) -> str:
    return " ".join(raw.replace("_", " ").split())


def _osmosis_reflection(language: str, scenario: Gradient | None = None) -> str:
    low, high, _, _ = _osmosis_sides(scenario)
    d_low, d_high = _display_side(low), _display_side(high)
    return _local(
        language,
        f"If {d_low} and {d_high} exchanged solutions, which way would you draw the net arrow? Why?",
        f"अगर {d_low} और {d_high} के घोल बदल दें तो शुद्ध बहाव का तीर किस ओर बनाएँगे? क्यों?",
        f"{d_low} aur {d_high} ke solutions swap karein toh net arrow kis taraf banayenge? Kyun?",
    )


def _osmosis_term_text(language: str) -> str:
    return _local(
        language,
        "Here, the English term for net water movement toward the higher-concentration solution is osmosis.",
        "यहाँ अधिक सांद्र घोल की ओर पानी के शुद्ध बहाव का अंग्रेज़ी शब्द osmosis है।",
        "Yahan zyada concentrated solution ki taraf net water flow ka English term osmosis hai.",
    )


def _osmosis_contrasts(language: str) -> dict[str, str]:
    return {
        "evaporation": _local(
            language,
            "Evaporation changes liquid into gas.",
            "Evaporation में तरल गैस बनता है।",
            "Evaporation mein liquid gas banta hai.",
        ),
        "filtration": _local(
            language,
            "Filtration uses a pressure difference to separate material.",
            "Filtration में दबाव के अंतर से पदार्थ अलग होते हैं।",
            "Filtration mein pressure difference se material alag hota hai.",
        ),
    }


def _osmosis_rule(language: str) -> str:
    return _local(
        language,
        "At equal pressure, osmosis here moves water overall through the selective membrane toward the more concentrated solution.",
        "यहाँ अधिक चीनी वाले घोल की ओर पानी के शुद्ध बहाव को osmosis कहते हैं।",
        "Yahan zyada sugar wale solution ki taraf net water flow ko osmosis kehte hain.",
    )


def _osmosis_extension(language: str, scenario: Gradient | None = None) -> str:
    return _local(
        language,
        "Swap the two sugar solutions. What reverses and why?",
        "दोनों घोल बदलें। क्या उलटेगा और क्यों?",
        "Solutions swap karo. Kya reverse hoga aur kyun?",
    )


def _osmosis_diagram(scenario: Gradient) -> Membrane:
    dest = scenario.prediction()
    if dest is None or dest == "none":
        raise ValueError("Osmosis diagram requires an unequal permeable gradient")
    return Membrane(scenario=scenario, destination=dest)


def _osmosis_blocks(
    mode: str, language: str, setting: str, scenario: Gradient | None = None
) -> tuple[list[tuple[str, str, str, str | None]], dict[str, Any]]:
    tr = lambda *args: _local(language, *args)
    g = scenario or Gradient(
        concentrations={"A": 1, "B": 5},
        water_passes=True,
        solute_passes=False,
        equal_pressure=True,
    )
    sides = list(g.concentrations.keys())
    s1, s2 = sides[0], sides[1]
    c1, c2 = g.concentrations[s1], g.concentrations[s2]
    low, high, c_low, c_high = _osmosis_sides(g)
    ds1, ds2 = _display_side(s1), _display_side(s2)
    dlow, dhigh = _display_side(low), _display_side(high)
    if mode == "story":
        return (
            [
                (
                    setting
                    + tr(
                        f", Mira must label the water arrow on a poster. {ds1} holds {c1}% sugar and {ds2} holds {c2}%. Her partner draws two arrows because water crosses both ways. Can both be right?",
                        f" मीरा को पोस्टर पर पानी की दिशा दिखानी है। {ds1} में {c1}% और {ds2} में {c2}% चीनी है। उसका साथी दोनों ओर तीर बनाता है क्योंकि पानी दोनों ओर जाता है। क्या दोनों सही हैं?",
                        f", Mira ko poster par water flow dikhana hai. {ds1} mein {c1}% aur {ds2} mein {c2}% sugar hai. Uska partner dono taraf arrows banata hai kyunki paani dono taraf jaata hai. Kya dono sahi hain?",
                    ),
                    "rule example",
                    "illustration",
                    None,
                ),
                (
                    tr(
                        f"Mira checks the membrane. Sugar stays put. At equal pressure and temperature, more water initially crosses toward {dhigh}, the more concentrated solution.",
                        f"मीरा झिल्ली जाँचती है। चीनी पार नहीं होती। समान दबाव और तापमान पर शुरू में अधिक पानी गाढ़े घोल {dhigh} की ओर जाता है।",
                        f"Mira membrane check karti hai. Sugar paar nahi hoti. Same pressure aur temperature par shuru mein zyada paani concentrated solution {dhigh} ki taraf jaata hai.",
                    ),
                    "rule example",
                    "fact",
                    None,
                ),
                (
                    tr(
                        f"She keeps both arrows for individual crossings and draws one bold arrow {dlow} → {dhigh} for the difference. That net movement is osmosis.",
                        f"वह अलग-अलग अणुओं के लिए दोनों तीर रखती है और अंतर दिखाने के लिए मोटा तीर {dlow} → {dhigh} बनाती है। यही शुद्ध बहाव osmosis है।",
                        f"Woh individual crossings ke dono arrows rakhti hai aur difference ke liye bold arrow {dlow} → {dhigh} banati hai. Ye net movement osmosis hai.",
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
                        "Trace the dashed barrier. Blue water molecules can cross it. The sugar squares stay on their own side.",
                        "टूटी रेखा झिल्ली है। नीले पानी के अणु पार जाते हैं। चीनी के चौकोर चिह्न अपनी ओर रहते हैं।",
                        "Dashed line membrane hai. Blue water molecules paar jaate hain. Sugar squares apni side rehte hain.",
                    ),
                    "rule example",
                    "fact",
                    None,
                ),
                (
                    tr(
                        f"Read the percentages above the chambers. {dhigh} has {c_high}% sugar compared with {c_low}% in {dlow}.",
                        f"ऊपर के प्रतिशत देखें। {dhigh} में {c_high}% और {dlow} में {c_low}% चीनी है।",
                        f"Upar percentages dekhein. {dhigh} mein {c_high}% aur {dlow} mein {c_low}% sugar hai.",
                    ),
                    "example",
                    "fact",
                    None,
                ),
                (
                    tr(
                        f"The arrow shows osmosis toward {dhigh} at equal pressure. Some water still moves back toward {dlow}.",
                        f"समान दबाव पर तीर {dhigh} की ओर osmosis दिखाता है। कुछ पानी {dlow} की ओर भी जाता है।",
                        f"Equal pressure par arrow {dhigh} ki taraf osmosis dikhata hai. Kuch paani {dlow} ki taraf bhi jaata hai.",
                    ),
                    "rule example",
                    "fact",
                    None,
                ),
            ],
            {
                "labels": tr(
                    ["Membrane", "Sugar levels", "Net arrow"],
                    ["झिल्ली", "चीनी की सांद्रता", "बहाव की दिशा"],
                    ["Membrane", "Sugar levels", "Net arrow"],
                )
            },
        )
    return (
        [
            (
                tr(
                    "At equal pressure, this membrane lets only water through.",
                    "दबाव समान है। इस झिल्ली से केवल पानी पार होता है।",
                    "Pressure same hai. Is membrane se sirf paani cross karta hai.",
                ),
                "rule",
                "fact",
                None,
            ),
            (
                tr(
                    f"Compare the sugar concentrations. {ds1} has {c1}% and {ds2} has {c2}%.",
                    f"चीनी की मात्रा की तुलना करें। {ds1} में {c1}% और {ds2} में {c2}% है।",
                    f"Sugar concentration compare karo. {ds1} mein {c1}% aur {ds2} mein {c2}% hai.",
                ),
                "example",
                "fact",
                None,
            ),
            (
                tr(
                    "Water moves both ways. Compare how much crosses each way to find the net direction.",
                    "पानी दोनों ओर जाता है। शुद्ध दिशा के लिए दोनों तरफ जाने वाली मात्रा की तुलना करें।",
                    "Paani dono taraf jaata hai. Net direction ke liye dono taraf ka flow compare karein.",
                ),
                "rule",
                "fact",
                None,
            ),
            (
                tr(
                    f"More water crosses toward the higher concentration in {dhigh}, so net flow is {dlow} → {dhigh}.",
                    f"{dhigh} में अधिक चीनी है, इसलिए शुद्ध बहाव {dlow} → {dhigh} है।",
                    f"{dhigh} mein zyada sugar hai, isliye net flow {dlow} → {dhigh} hai.",
                ),
                "rule example",
                "worked",
                None,
            ),
        ],
        {},
    )


def _osmosis_transfer(pair: Pair, language: str) -> Pair:
    prompt = _local(
        language,
        "At equal pressure and temperature, jar X has 4% sugar and jar Y 2%. Only water crosses. Predict net flow and explain.",
        "समान दबाव और तापमान पर X में 4% और Y में 2% चीनी है। सिर्फ पानी पार होता है। शुद्ध बहाव किस ओर होगा और क्यों?",
        "Same pressure aur temperature par X mein 4% aur Y mein 2% sugar hai. Sirf paani cross karta hai. Net flow kidhar aur kyun?",
    )
    scenario = Gradient(
        concentrations={"X": 4, "Y": 2},
        equal_pressure=True,
        water_passes=True,
        solute_passes=False,
    )
    recognition = (
        "Which term names the net movement of water through a selective membrane due to "
        "concentration differences? Filtration, evaporation or osmosis?"
    )
    expected = f"Toward {scenario.prediction()} due to higher impermeant sugar."
    return pair.model_copy(
        update=dict(
            application=prompt,
            terminology=recognition,
            scenario=scenario,
            expected_application=expected,
        )
    )


_OSMOSIS_LABEL_PAIRS = (
    ("Beaker P", "Beaker Q"),
    ("Jar X", "Jar Y"),
    ("Chamber M", "Chamber N"),
    ("Flask R", "Flask S"),
    ("Tank C", "Tank D"),
    ("Tube U", "Tube V"),
    ("Cup J", "Cup K"),
    ("Vessel E", "Vessel F"),
)
_OSMOSIS_CONC_PAIRS = (
    (2, 9), (3, 12), (4, 15), (7, 2), (10, 3), (14, 5), (1, 8), (6, 18),
    (11, 4), (5, 16), (8, 2), (13, 6), (3, 11), (15, 7), (4, 12), (9, 1),
)


def _legacy_fingerprint(**payload):
    # Pre-D histories included vessel names and the constant position offset.
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:20]


def _exhausted():
    raise Problem(422, "No unused scientific scenario remains", code="scenario_exhausted",
                  kind=FailureKind.SEMANTIC)


_OSMOSIS_CURSOR = 0


def _osmosis_sample_scenario(exclude_fingerprints: Iterable[str] = (), *, advance: bool = False) -> Gradient:
    global _OSMOSIS_CURSOR
    excluded = set(exclude_fingerprints)
    total = len(_OSMOSIS_CONC_PAIRS)
    start = _OSMOSIS_CURSOR
    for i in range(total):
        idx = (start + i) % len(_OSMOSIS_LABEL_PAIRS)
        cidx = (start * 3 + i) % len(_OSMOSIS_CONC_PAIRS)
        l1, l2 = _OSMOSIS_LABEL_PAIRS[idx]
        c1, c2 = _OSMOSIS_CONC_PAIRS[cidx]
        scenario = Gradient(concentrations={l1: c1, l2: c2}, water_passes=True,
                            solute_passes=False, equal_pressure=True)
        if excluded and any(_legacy_fingerprint(
                kind="gradient", concentrations=sorted(((left, c1), (right, c2))),
                water_passes=True, solute_passes=False, equal_pressure=True) in excluded
                for left, right in _OSMOSIS_LABEL_PAIRS):
            continue
        if scenario_fingerprint(scenario) not in excluded:
            if advance:
                _OSMOSIS_CURSOR = (start + i + 1) % total
            return scenario
    _exhausted()


def _gradient_entities(scenario: Gradient):
    for label in sorted(scenario.concentrations, key=len, reverse=True):
        yield r"(?<!\w)" + re.escape(_display_side(label)) + r"(?!\w)"
    for pct in sorted(set(scenario.concentrations.values()), reverse=True):
        yield rf"(?<!\d){pct}\s*(?:%|percent\b)"


def _gradient_association_ok(norm: str, scenario: Gradient) -> bool:
    """Verify each typed Gradient label stays paired with its own concentration value."""
    label_pos: dict[str, int] = {}
    for label in scenario.concentrations:
        match = re.search(r"(?<!\w)" + re.escape(_display_side(label)) + r"(?!\w)", norm, re.I)
        if not match:
            return False
        label_pos[label] = match.start()
    pct_matches = [(m.start(), int(m.group(1))) for m in re.finditer(r"(?<!\d)([0-9]+)%", norm)]
    expected_vals = sorted(scenario.concentrations.values())
    if sorted(v for _, v in pct_matches) != expected_vals or len(pct_matches) != 2:
        return False
    (l1, l2) = list(scenario.concentrations.keys())
    # Assign each percentage to its closest label; reject swapped pairings.
    p_a, p_b = pct_matches[0], pct_matches[1]
    d_direct = abs(label_pos[l1] - p_a[0]) + abs(label_pos[l2] - p_b[0])
    d_cross = abs(label_pos[l1] - p_b[0]) + abs(label_pos[l2] - p_a[0])
    if d_direct == d_cross:
        return False
    if d_direct < d_cross:
        paired = {l1: p_a[1], l2: p_b[1]}
    else:
        paired = {l1: p_b[1], l2: p_a[1]}
    return paired == scenario.concentrations


def _gradient_leak(text: str, scenario: Gradient) -> bool:
    labels = "|".join(re.escape(" ".join(k.replace("_", " ").split())) for k in scenario.concentrations)
    names = rf"(?:{labels})"
    return bool(re.search(
        rf"\b(?:towards?|to|into|from)\s+(?:the\s+)?{names}\b|→|->|"
        rf"\b{names}\s+(?:से|se)\s+{names}\b|{names}\s+(?:की ओर|की तरफ|ki taraf|ki aur)|"
        r"\b(?:higher|lower|more concentrated|more dilute)\b",
        " ".join(text.replace("_", " ").split()), re.I))


def _osmosis_application(pair: Pair) -> str:
    scenario = pair.scenario
    app = pair.application
    expected = pair.expected_application
    vals = list(scenario.concentrations.values())
    if not scenario.water_passes or scenario.solute_passes or not scenario.equal_pressure:
        raise Problem(422, "Unsupported gradient conditions", kind=FailureKind.SEMANTIC)
    if len(vals) != 2 or vals[0] == vals[1] or scenario.prediction() is None:
        raise Problem(422, "Gradient concentrations must differ with a solvable prediction",
                      kind=FailureKind.SEMANTIC)
    low, high = sorted(scenario.concentrations, key=scenario.concentrations.get)
    n_low = " ".join(low.replace("_", " ").casefold().split())
    n_high = " ".join(high.replace("_", " ").casefold().split())
    norm_app = " ".join(app.replace("_", " ").casefold().split())
    norm_exp = " ".join(expected.replace("_", " ").casefold().split())
    esc_low, esc_high = re.escape(n_low), re.escape(n_high)
    missing_labels = [
        lbl for lbl, esc in ((low, esc_low), (high, esc_high))
        if not re.search(rf"(?<!\w){esc}(?!\w)", norm_app)
    ]
    if missing_labels:
        detail = f"Gradient application prompt does not match scenario labels (missing: {', '.join(missing_labels)})"
        raise Problem(422, detail, kind=FailureKind.SEMANTIC)
    if not n_low or not n_high or n_low == n_high:
        raise Problem(422, "Expected two distinct labelled concentrations", kind=FailureKind.SEMANTIC)
    if _gradient_leak(app, scenario):
        raise Problem(422, "Application prompt leaks water direction", kind=FailureKind.SEMANTIC)
    if (
        "left" not in (n_low, n_high)
        and "right" not in (n_low, n_high)
        and re.search(r"\b(?:left|right)\s+side\b|\bleft\s+(?:to|→|->)\s+right\b|\bright\s+(?:to|→|->)\s+left\b", norm_exp)
    ):
        raise Problem(422, "Gradient expected answer invents left/right labels not in scenario",
                      kind=FailureKind.SEMANTIC)
    forward = re.search(
        rf"(?<!\w)(?:{esc_low}\s+(?:to|toward|towards|→|->)\s+{esc_high}|(?:to|toward|towards)\s+{esc_high})(?!\w)",
        norm_exp,
    )
    reversed_dir = re.search(
        rf"(?<!\w){esc_high}\s+(?:to|toward|towards|→|->)\s+{esc_low}(?!\w)",
        norm_exp,
    )
    if reversed_dir or not forward or re.search(rf"\b(?:to|towards?)\s+{esc_low}(?!\w)", norm_exp):
        raise Problem(422, "Gradient expected answer must state the correct scenario label direction",
                      kind=FailureKind.SEMANTIC)
    if re.search(
        r"\b(?:toward|towards|to)\s+(?:the\s+)?(?:lower\s+sugar|less\s+sugary|more\s+dilute|lower\s+concentration)\b"
        r"|\bsugar\s+(?:crosses|moves\s+across|passes\s+through)\b",
        norm_exp,
    ):
        raise Problem(422, "Gradient expected answer contains a contradictory osmosis explanation",
                      kind=FailureKind.SEMANTIC)
    texts = [norm_app]
    if re.search(r"%|\bpercent\b", norm_exp):
        texts.append(norm_exp)
    for text in texts:
        if len(re.findall(r"%|\bpercent\b", text)) != 2:
            raise Problem(422, "Expected exactly two concentrations", kind=FailureKind.SEMANTIC)
        for label, escaped in ((low, esc_low), (high, esc_high)):
            binding = (rf"(?<!\w){escaped}(?!\w)\s*(?:(?:has|contains|containing|with|at|is)\s+|[:=(]\s*)?"
                       rf"{scenario.concentrations[label]}\s*(?:%|percent\b)")
            if not re.search(binding, text):
                raise Problem(422, "Gradient label and concentration mismatch", kind=FailureKind.SEMANTIC)
    return _osmosis_prompt(scenario)


def _osmosis_prompt(scenario: Gradient) -> str:
    vals = list(scenario.concentrations.values())
    givens = " and ".join(f"{_display_side(label)} ({pct}% sugar)" for label, pct in scenario.concentrations.items())
    question = ("Which way is the net flow of water and why?" if vals[0] % 2
                else "In which direction will water move overall, and why?")
    return (f"A membrane separates {givens}. Temperature and pressure are equal on both sides. "
            f"Only water can cross. {question}")


def _osmosis_canonical_expected(scenario: Gradient) -> str | None:
    if not scenario.water_passes:
        return "No net water movement because water cannot cross the membrane."
    if scenario.solute_passes or not scenario.equal_pressure:
        return None
    low, high, c_low, c_high = _osmosis_sides(scenario)
    if c_low == c_high:
        return "No net water movement because both solutions have equal sugar concentration."
    d_low, d_high = _display_side(low), _display_side(high)
    return (
        f"Net water movement is from {d_low} ({c_low}% sugar) to {d_high} ({c_high}% sugar) "
        "because at equal pressure only water crosses toward the higher sugar concentration."
    )


def _osmosis_offline_transfer(scenario: Gradient, candidate: str) -> tuple[str, str | None] | None:
    if "X" in scenario.concentrations:
        return {
            "Y to X because X has more sugar.": ("correct", None),
            "X to Y because water goes to less sugar.": ("incorrect", "reversed_gradient"),
            "Y to X": ("partial", None),
        }.get(candidate, ("ambiguous", None))
    return None


# --- Derivative (Mathematics) ---


def _derivative_pair() -> Pair:
    pack = PACKS["derivative"]
    page = DEMOS["derivative"].pages[0]
    return Pair(
        scenario=Motion(a=1, b=0, c=0, seconds=3),
        concept="derivative",
        application=(
            "Position x=t² metres at time t seconds. How fast and in which "
            "direction is the object moving at 3 seconds? Explain."
        ),
        terminology=pack.terminology_prompt.replace("condensation", "filtration"),
        expected_application="Slope 2t at 3 gives +6 m/s.",
        term="derivative",
        variants=["derivative", "first derivative", "डेरिवेटिव"],
        misconceptions={
            "distance_as_speed": "Position equals velocity",
            "average": "Use x/t for instantaneous velocity",
        },
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=page.text,
    )


def _derivative_localized_application(language: str) -> str:
    return {
        "hi": "समय t सेकंड पर वस्तु की स्थिति x=t² मीटर है। 3 सेकंड पर वस्तु कितनी तेज़ और किस दिशा में चल रही है? कारण बताइए।",
        "hinglish": "Time t seconds par object ki position x=t² metres hai. 3 seconds par object kitni tez aur kis direction mein chal raha hai? Reason batao.",
    }[language]


def _derivative_clarification_terminology(language: str, evidence: Any) -> str:
    return {
        "hi": "उस क्षण का वेग निकालने के लिए इस्तेमाल की गई गणितीय क्रिया का अंग्रेज़ी नाम क्या है?",
        "hinglish": "Us pal ki velocity nikaalne ke liye use kiye gaye operation ka English term kya hai?",
    }.get(language, "Which English term names the operation used to find the velocity at that instant?")


def _derivative_clarification_application(language: str, status: str) -> str:
    if status == "contradictory":
        return {
            "hi": "आपका अंतिम वेग दिशा और इकाई सहित क्या है? कारण बताएं।",
            "hinglish": "Aapki final velocity direction aur units ke saath kya hai? Reason batayein.",
        }.get(language, "Which signed velocity is your final answer? Include units and explain why.")
    return {
        "hi": "दिए गए समय पर वेग क्या होगा? दिशा, इकाई और अपना तर्क बताएं।",
        "hinglish": "Diye gaye time par velocity kya hogi? Direction, units aur reason batayein.",
    }.get(language, "What velocity do you predict at the stated time? Include direction, units and your reasoning.")


def _derivative_passage(quote: str, applied: bool) -> str | None:
    if quote == MATH:
        end = "At 2 seconds" if applied else "For x(t)"
        return MATH[MATH.index("The derivative") : MATH.index(end)].strip()
    return None


def _derivative_rule_context(quote: str) -> str | None:
    if quote == MATH:
        return MATH[MATH.index("Position itself") : MATH.index("An integral")].strip()
    return None


def _grounded_position_claim(scenario: Motion, obs: Any, text: str | None, literal: Fraction) -> bool:
    """Prove one explicit position-as-velocity error across the entire answer."""
    if (not text or obs.misconception != "distance_as_speed" or not obs.reasoning_present
            or obs.reasoning != "wrong" or not obs.reasoning_quote):
        return False
    t = scenario.seconds
    if literal != scenario.a * t * t + scenario.b * t + scenario.c:
        return False
    # Require the complete quantity and a direct equality, with no unparsed claims or qualifiers.
    if not re.fullmatch(rf"{_NUMBER}\s*{_SPEED}", obs.student_answer_span.replace("−", "-")):
        return False
    if not re.fullmatch(r"(?:position|स्थिति)\s*(?:is|equals|=|hi|ही)\s*(?:velocity|speed|वेग)"
                        r"(?:\s+(?:hai|है))?", obs.reasoning_quote, re.I):
        return False
    return bool(re.fullmatch(
        rf"{re.escape(obs.reasoning_quote)}[.,।]?\s*(?:so|therefore|isliye|इसलिए)?\s*"
        rf"(?:(?:at\s+)?{t}\s*(?:s|seconds?|सेकंड)\s*(?:par|पर)?\s*)?"
        r"(?:(?:velocity|speed|वेग)\s*(?:is|=)?\s*)?"
        rf"{re.escape(obs.student_answer_span)}(?:\s+(?:hai|है))?[.।!]?", text.strip(), re.I,
    ))


def _derivative_verify(scenario: Motion, obs: Any, text: str | None) -> ScenarioVerdict:
    expected = scenario.prediction()
    if expected is None:
        return ScenarioVerdict(override="ambiguous", reason="INVALID_SCENARIO")
    answer = obs.student_answer_span
    value = _velocity(obs.prediction)
    literal = _velocity(answer)
    if literal is None:
        # Only unwrap a complete velocity phrase, never search prose for a convenient number.
        phrase = re.fullmatch(
            rf"(?:(?i:velocity|veg|वेग)\s+)?([+−-]\d{{1,12}}(?:\.\d{{1,8}})?\s*{_SPEED})"
            r"(?:\s+(?:hogi|hai|होगी|है))?[.।!]?", answer.strip(),
        )
        if phrase:
            if re.search(re.escape(answer.strip()) + r"(?:[^\s.,;!।]|\s+[/^²³⁻⁺])", text or answer):
                return ScenarioVerdict(override="ambiguous", reason="UNIT_CONFLICT")
            if re.search(r"\b(?:not|never|no|nahin?|or|ya|maybe)\b|नहीं|नही|(?:^|\s)या\s", text or answer, re.I):
                return ScenarioVerdict(override="ambiguous", reason="UNCERTAIN_BODY")
            literal = _velocity(phrase[1])
    if value is None or literal is None:
        return ScenarioVerdict(override="ambiguous", reason="PREDICTION_PARSE" if value is None else "SPAN_PARSE")
    if conflict := _motion_conflict(text or answer, answer, literal):
        return ScenarioVerdict(override="contradictory", reason=conflict)
    if text and obs.reasoning_quote and _CORRECTION.search(text):
        active = _CORRECTION.split(text)[-1]
        if obs.reasoning_quote in text and obs.reasoning_quote not in active:
            return ScenarioVerdict(override="ambiguous", reason="STALE_REASONING")
    if value != literal:
        if value * literal < 0:
            return ScenarioVerdict(override="ambiguous", reason="SIGN_CONFLICT")
        if literal != int(expected) and _grounded_position_claim(scenario, obs, text, literal):
            return ScenarioVerdict(correct=False, reason="GROUNDED_POSITION", requires_single_turn=True)
        return ScenarioVerdict(override="ambiguous", reason="EXTRACTION_DISAGREEMENT")
    if obs.reasoning_quote and "=" in obs.reasoning_quote:
        equation = obs.reasoning_quote.strip(" .।!")
        if re.fullmatch(r"[+0-9./ =−-]+", equation) and _velocity(equation) != value:
            return ScenarioVerdict(override="ambiguous", reason="EQUATION_CONFLICT")
    correct = value == int(expected)
    if obs.misconception == "distance_as_speed":
        t = scenario.seconds
        if value != scenario.a * t * t + scenario.b * t + scenario.c:
            return ScenarioVerdict(override="ambiguous", reason="MISCONCEPTION_CONFLICT")
    return ScenarioVerdict(correct=correct,
                           reason="SIGN_CONFLICT" if value and value == -int(expected) else None)


def _derivative_excerpts(text: str) -> dict[str, str]:
    cuts = ["The derivative", "For x(t)", "An integral", "Position graph"]
    offsets = [text.index(k) for k in cuts]
    return {name: text[a:b].strip() for name, a, b in zip(("rule", "example", "terms"), offsets, offsets[1:])}


def _motion_metrics(scenario: Motion | None) -> tuple[Motion, int, int, int, int, str, str, str, str]:
    s = scenario or Motion(a=1, b=0, c=0, seconds=3)
    t = s.seconds
    pos = s.a * t * t + s.b * t + s.c
    vel = 2 * s.a * t + s.b
    vel_sign = f"+{vel}" if vel > 0 else str(vel)
    if (s.a, s.b, s.c) == (1, 0, 0):
        eq_plain = "x = t²"
        deriv_plain = "2t"
        latex_eq = r"x(t)=t^2,\quad \frac{dx}{dt}=2t"
        latex_eval = rf"v({t})=2({t})={vel_sign}\,\mathrm{{m/s}}"
    else:
        terms = []
        if s.a == 1:
            terms.append("t²")
        elif s.a == -1:
            terms.append("-t²")
        elif s.a != 0:
            terms.append(f"{s.a}t²")
        if s.b != 0:
            mag = abs(s.b)
            bt = "t" if mag == 1 else f"{mag}t"
            terms.append((" + " if s.b > 0 else " - ") + bt if terms else ("" if s.b > 0 else "-") + bt)
        if s.c != 0 or not terms:
            terms.append((" + " if s.c > 0 else " - ") + str(abs(s.c)) if terms else str(s.c))
        eq_plain = "x = " + "".join(terms)
        dterms = []
        if 2 * s.a == 1:
            dterms.append("t")
        elif 2 * s.a == -1:
            dterms.append("-t")
        elif s.a != 0:
            dterms.append(f"{2 * s.a}t")
        if s.b != 0 or not dterms:
            dterms.append((" + " if s.b > 0 else " - ") + str(abs(s.b)) if dterms else str(s.b))
        deriv_plain = "".join(dterms)
        eq_tex = eq_plain.replace("t²", "t^2").replace("x = ", "x(t)=")
        latex_eq = rf"{eq_tex},\quad \frac{{dx}}{{dt}}={deriv_plain}"
        latex_eval = rf"v({t})={vel_sign}\,\mathrm{{m/s}}"
    return s, t, pos, vel, int(vel > 0), eq_plain, deriv_plain, latex_eq, latex_eval


def _average_explanation(s: Motion, language: str) -> str:
    t = s.seconds
    displacement = s.a * t * t + s.b * t
    average = f"{displacement}/{t} = {displacement // t} m/s"
    change = {
        1: ("increases", "बढ़ती है", "badhti hai"),
        -1: ("decreases", "घटती है", "ghatti hai"),
        0: ("stays constant", "स्थिर रहती है", "constant rehti hai"),
    }[(s.a > 0) - (s.a < 0)]
    return _local(
        language,
        f"Subtract the initial position ({s.c} m) from the final position. Average velocity is {average}. "
        f"The slope {change[0]}. Use the tangent for instantaneous velocity.",
        f"अंतिम स्थिति से आरंभिक स्थिति ({s.c} m) घटाएँ। औसत वेग {average} है। "
        f"ढाल {change[1]}। तात्कालिक वेग के लिए स्पर्शरेखा देखें।",
        f"Final position se initial position ({s.c} m) ghatao. Average velocity {average} hai. "
        f"Slope {change[2]}. Instantaneous velocity ke liye tangent dekho.",
    )


def _derivative_focus_prompts(language: str, scenario: Motion | None = None) -> dict[str, str]:
    s, t, pos, _, _, _, _, _, _ = _motion_metrics(scenario)
    return {
        "distance_as_speed": _local(
            language,
            f"The position at {t} s is {pos} m. Metres locate the cart. Velocity needs a change in position per second.",
            f"{t} s पर स्थिति {pos} m है। मीटर जगह बताते हैं। वेग के लिए प्रति सेकंड स्थिति का बदलाव देखें।",
            f"{t} s par position {pos} m hai. Metres jagah batate hain. Velocity ke liye per second position ka change dekhein.",
        ),
        "average": _average_explanation(s, language),
    }


def _derivative_reflection(language: str, scenario: Motion | None = None) -> str:
    _, t, _, _, _, _, _, _, _ = _motion_metrics(scenario)
    alt_t = max(1, t - 1) if t > 1 else t + 1
    return _local(
        language,
        f"Pause at {alt_t} s instead. Which slope would you use, and in what units?",
        f"अब {alt_t} s पर रोकें। कौन सी ढाल लेंगे और किस इकाई में?",
        f"Ab {alt_t} s par pause karein. Kaunsi slope lenge aur kis unit mein?",
    )


def _derivative_term_text(language: str) -> str:
    return _local(
        language,
        "The English term for instantaneous rate of change is derivative.",
        "तात्कालिक परिवर्तन दर का अंग्रेज़ी शब्द derivative है।",
        "Instantaneous rate of change ka English term derivative hai.",
    )


def _derivative_contrasts(language: str) -> dict[str, str]:
    return {
        "integral": _local(
            language,
            "An integral accumulates changes.",
            "Integral बदलावों को जोड़ता है।",
            "Integral changes ko jodta hai.",
        ),
        "mean": _local(
            language,
            "A mean averages values.",
            "Mean मानों का औसत है।",
            "Mean values ka average hai.",
        ),
    }


def _derivative_rule(language: str) -> str:
    return _local(
        language,
        "The derivative of position with respect to time gives instantaneous velocity.",
        "समय के सापेक्ष स्थिति का derivative उस क्षण का वेग देता है।",
        "Time ke respect mein position ka derivative us pal ki velocity deta hai.",
    )


def _derivative_extension(language: str, scenario: Motion | None = None) -> str:
    s, t, _, _, _, eq_plain, _, _, _ = _motion_metrics(scenario)
    target_t = t + 1
    target_v = 2 * s.a * target_t + s.b
    eq_compact = eq_plain.replace(" ", "")
    return _local(
        language,
        f"For {eq_compact}, when is the tangent slope {target_v} m/s? Explain.",
        f"{eq_compact} में स्पर्शरेखा की ढाल {target_v} m/s कब होगी और क्यों?",
        f"{eq_compact} ke liye tangent slope {target_v} m/s kab hogi aur kyun?",
    )


def _derivative_diagram(scenario: Motion) -> Tangent:
    t = scenario.seconds
    position = scenario.a * t * t + scenario.b * t + scenario.c
    velocity = int(scenario.prediction())
    return Tangent(scenario=scenario, position=position, velocity=velocity)


def _derivative_blocks(
    mode: str, language: str, setting: str, scenario: Motion | None = None
) -> tuple[list[tuple[str, str, str, str | None]], dict[str, Any]]:
    tr = lambda *args: _local(language, *args)
    s, t, pos, vel, is_pos, eq_plain, deriv_plain, latex_eq, latex_eval = _motion_metrics(scenario)
    vel_sign = f"+{vel}" if vel > 0 else str(vel)
    sign_word = tr(
        "positive" if is_pos else "negative" if vel < 0 else "zero",
        "धनात्मक" if is_pos else "ऋणात्मक" if vel < 0 else "शून्य",
        "positive" if is_pos else "negative" if vel < 0 else "zero",
    )
    if mode == "story":
        return (
            [
                (
                    setting
                    + tr(
                        f", Arun freezes a cart video at {t} s. The marker reads {pos} m. His partner needs a velocity caption for that frame. Would dividing by the clip length work?",
                        f" अरुण गाड़ी का वीडियो {t} s पर रोकता है। निशान {pos} m दिखाता है। उसके साथी को इस फ़्रेम पर वेग लिखना है। क्या अंतिम स्थिति को वीडियो की अवधि से भाग देना सही होगा?",
                        f", Arun cart ka video {t} s par rokta hai. Marker {pos} m dikhata hai. Partner ko us frame ki velocity likhni hai. Kya clip ki duration se divide karna sahi hoga?",
                    ),
                    "example",
                    "illustration",
                    None,
                ),
                (
                    tr(
                        f"He plots {eq_plain}. ",
                        f"वह {eq_plain} का ग्राफ़ बनाता है। ",
                        f"Woh {eq_plain} plot karta hai. ",
                    ) + _average_explanation(s, language),
                    "rule example",
                    "fact",
                    None,
                ),
                (
                    tr(
                        f"Arun labels the frame {vel_sign} m/s. The derivative {deriv_plain} gives the tangent slope at {t} s. He keeps {pos} m as the position label.",
                        f"अरुण फ़्रेम पर {vel_sign} m/s लिखता है। derivative {deriv_plain} से {t} s पर स्पर्शरेखा की ढाल मिलती है। {pos} m स्थिति का लेबल रहता है।",
                        f"Arun frame par {vel_sign} m/s likhta hai. Derivative {deriv_plain} se {t} s par tangent ki slope milti hai. {pos} m position ka label rehta hai.",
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
                        "Follow the blue curve from left to right. Its height gives position in metres as time increases.",
                        "नीले वक्र को बाएँ से दाएँ देखें। ऊँचाई समय के साथ स्थिति मीटर में दिखाती है।",
                        "Blue curve left se right dekhein. Height time ke saath position metres mein dikhati hai.",
                    ),
                    "example",
                    "fact",
                    None,
                ),
                (
                    tr(
                        f"At the dot, read {t} s horizontally and {pos} m vertically. Neither coordinate measures a rate.",
                        f"बिंदु पर क्षैतिज मान {t} s और ऊर्ध्वाधर मान {pos} m है। दोनों में से कोई भी दर नहीं है।",
                        f"Dot par horizontal value {t} s aur vertical {pos} m hai. Dono mein se koi bhi rate nahi hai.",
                    ),
                    "example",
                    "fact",
                    None,
                ),
                (
                    tr(
                        "Follow the orange tangent. Its slope is the derivative at the dot, measured in metres per second.",
                        "नारंगी स्पर्शरेखा देखें। इसकी ढाल उस बिंदु पर derivative है, मीटर प्रति सेकंड में।",
                        "Orange tangent dekhein. Uski slope dot par derivative hai, metres per second mein.",
                    ),
                    "rule example",
                    "worked",
                    latex_eval,
                ),
            ],
            {
                "labels": tr(
                    ["Position curve", f"Point at {t} s", "Tangent slope"],
                    ["स्थिति वक्र", f"{t} s पर बिंदु", "स्पर्शरेखा की ढाल"],
                    ["Position curve", f"{t} s ka point", "Tangent ki slope"],
                )
            },
        )
    return (
        [
            (
                tr(
                    f"Given {eq_plain}, find velocity at {t} s. We need the slope at a point because the rate varies with time.",
                    f"{eq_plain} के लिए {t} s पर वेग निकालें। दर समय के साथ बदलती है इसलिए उस बिंदु की ढाल चाहिए।",
                    f"{eq_plain} ke liye {t} s par velocity nikalein. Rate time ke saath badalta hai isliye us point ki slope chahiye.",
                ),
                "rule example",
                "fact",
                None,
            ),
            (
                tr(
                    "Find the tangent slope using the power rule.",
                    "घात नियम से स्पर्शरेखा की ढाल निकालें।",
                    "Power rule se tangent ki slope nikalo.",
                ),
                "rule example",
                "worked",
                latex_eq,
            ),
            (
                tr(
                    f"Substitute {t} seconds for t. The {sign_word} slope gives a {sign_word} velocity.",
                    f"t की जगह {t} सेकंड रखें। {sign_word} ढाल से {sign_word} वेग मिलता है।",
                    f"t ki jagah {t} seconds rakhein. {sign_word.capitalize()} slope se {sign_word} velocity milti hai.",
                ),
                "rule example",
                "worked",
                latex_eval,
            ),
        ],
        {},
    )


def _derivative_transfer(pair: Pair, language: str) -> Pair:
    prompt = _local(
        language,
        "A trolley has position x=t² metres. At 6 seconds find its signed velocity and explain.",
        "एक ट्रॉली की स्थिति x=t² मीटर है। 6 सेकंड पर दिशा सहित वेग निकालें और कारण बताएं।",
        "Trolley ki position x=t² metres hai. 6 seconds par signed velocity kya hai aur kyun?",
    )
    scenario = Motion(a=1, b=0, c=0, seconds=6)
    recognition = "Which operation gives instantaneous velocity from position versus time? Mean, derivative or integral?"
    expected = f"Evaluate slope 2t to get +{scenario.prediction()} m/s."
    return pair.model_copy(
        update=dict(
            application=prompt,
            terminology=recognition,
            scenario=scenario,
            expected_application=expected,
        )
    )


_MOTION_TUPLES = (
    (1, 2, 1, 4), (1, 3, 2, 4), (2, 1, 0, 3), (1, 4, 0, 2), (2, 0, 3, 3),
    (1, 1, 5, 5), (-1, 6, 2, 2), (1, 2, 3, 5), (2, 3, 1, 2), (1, 0, 4, 5),
    (-1, 8, 0, 3), (2, 2, 0, 4), (1, 3, 0, 6), (2, 0, 1, 5), (1, 4, 2, 3),
    (-1, 10, 1, 4),
)


_MOTION_CURSOR = 0


def _derivative_sample_scenario(exclude_fingerprints: Iterable[str] = (), *, advance: bool = False) -> Motion:
    global _MOTION_CURSOR
    excluded = set(exclude_fingerprints)
    total = len(_MOTION_TUPLES)
    start = _MOTION_CURSOR
    for i in range(total):
        a, b, c, seconds = _MOTION_TUPLES[(start + i) % total]
        scenario = Motion(a=a, b=b, c=c, seconds=seconds)
        if (scenario_fingerprint(scenario) not in excluded
                and _legacy_fingerprint(kind="motion", **scenario.model_dump()) not in excluded):
            if advance:
                _MOTION_CURSOR = (start + i + 1) % total
            return scenario
    _exhausted()


_VELOCITY_UNITS = r"(?:m\s*/\s*s|m\s*s(?:⁻¹|\^-1|-1)|metres per second|meters per second)"


def _motion_leak(text: str, scenario: Motion) -> bool:
    return bool(re.search(rf"\d\s*{_VELOCITY_UNITS}|(?:velocity|speed|slope|वेग)\s+(?:is\s+)?"
                          r"(?:positive|negative|zero|धनात्मक|ऋणात्मक|शून्य)\b", text, re.I))


def _motion_association_ok(text: str, scenario: Motion) -> bool:
    return bool(re.search(rf"(?<!\d){scenario.seconds}\s*(?:seconds?\b|s\b|सेकंड|सेकण्ड)", text, re.I))


def _motion_application(pair: Pair) -> str:
    s = pair.scenario
    if (s.a == 0 and s.b == 0) or not 1 <= s.seconds <= 20:
        raise Problem(422, "Motion scenario parameters out of supported range", kind=FailureKind.SEMANTIC)
    app = pair.application.replace("−", "-").replace("^2", "²")
    units = _VELOCITY_UNITS
    if _motion_leak(app, s):
        raise Problem(422, "Application prompt leaks velocity", kind=FailureKind.SEMANTIC)
    equations = list(re.finditer(
        r"\bx(?:\s*\(\s*t\s*\))?\s*=\s*([+\-0-9t²* \t]+)"
        r"(?=[,;?)]|\.(?!\d)|\b(?:metres|meters|m|where|and|for|at|in|with)\b)", app, re.I))
    if len(equations) != 1:
        raise Problem(422, "Expected one complete motion equation", kind=FailureKind.SEMANTIC)
    equation = equations[0]
    if re.search(r"\d\s+\d", equation[1]):
        raise Problem(422, "Invalid motion coefficient", kind=FailureKind.SEMANTIC)
    rhs = re.sub(r"\s+", "", equation[1])
    if s.a and "t²" not in rhs:
        raise Problem(422, "Motion application is missing the quadratic exponent", kind=FailureKind.SEMANTIC)
    # Require the whole polynomial, including the absence of unexpected terms.
    if not re.fullmatch(r"[+-]?(?:\d+\*?)?t²(?:[+-](?:\d+\*?)?t)?(?:[+-]\d+)?|"
                        r"[+-]?(?:\d+\*?)?t(?:[+-]\d+)?", rhs):
        raise Problem(422, "Invalid motion polynomial", kind=FailureKind.SEMANTIC)
    coeff = {"t²": 0, "t": 0, "": 0}
    for term in re.findall(r"[+-]?[^+-]+", rhs):
        power = "t²" if term.endswith("t²") else "t" if term.endswith("t") else ""
        number = term.removesuffix(power).removesuffix("*")
        coeff[power] = int(number + "1" if number in ("", "+", "-") else number)
    for power, value, name in (("t²", s.a, "quadratic coefficient"), ("t", s.b, "linear coefficient"),
                               ("", s.c, "constant term")):
        if coeff[power] != value:
            raise Problem(422, f"Motion {name} mismatch", kind=FailureKind.SEMANTIC)

    context = app[:equation.start()] + " " + app[equation.end():]
    time = rf"\b(?:at\s+(?:time\s+)?(?:t\s*=\s*)?|t\s*=\s*){s.seconds}\s*(?:s|seconds?)\b"
    context, count = re.subn(time, "", context, flags=re.I)
    if count != 1:
        raise Problem(422, "Motion evaluation time mismatch", kind=FailureKind.SEMANTIC)
    if re.search(r"\d|[=²]", context, re.I):
        raise Problem(422, "Application prompt leaks velocity or adds quantities", kind=FailureKind.SEMANTIC)

    _, t, _, velocity, _, equation_text, derivative, _, _ = _motion_metrics(s)
    key = pair.expected_application.strip().replace("−", "-")
    if key != _derivative_canonical_expected(s):
        if re.search(r"km/h|mph|cm/s|m\s*/\s*s\s*(?:²|\^2|/)", key, re.I):
            raise Problem(422, "Incorrect velocity units", kind=FailureKind.SEMANTIC)
        if not re.search(units, key):
            raise Problem(422, "Missing velocity units", kind=FailureKind.SEMANTIC)
        prefix = (rf"(?:Derivative gives|Velocity is|v\s*=|Slope at {t} s gives|"
                  rf"dx/dt = {re.escape(derivative)} gives|Rate is {re.escape(derivative)}, giving)")
        # Older worked keys can include the equation, derivative and substitution.
        if "Substituting" in key:
            substitution = derivative.replace("t", f"({t})")
            worked = (rf"[a-zA-Z ,]+{re.escape(equation_text)}[a-zA-Z ,]+v = {re.escape(derivative)}\. "
                      rf"Substituting t = {t} seconds[a-zA-Z ,]+{re.escape(substitution)} = ")
            key = re.sub("^" + worked, "", key)
        result = re.fullmatch(rf"(?:{prefix}\s*)?([+-]?\d+)\s*{units}(?: at {t} (?:s|seconds?))?\.?", key)
        if not result or int(result[1]) != velocity:
            raise Problem(422, "Motion key does not match calculated velocity", kind=FailureKind.SEMANTIC)
    return _motion_prompt(s)


def _motion_prompt(s: Motion) -> str:
    _, t, _, _, _, equation_text, _, _, _ = _motion_metrics(s)
    if t % 2:
        return (f"A cart moves along a line. Its position in metres is {equation_text}, with t in seconds. "
                f"What is its instantaneous velocity at {t} seconds and why?")
    return (f"A robot travels along a track. Its position in metres is {equation_text}, with t in seconds. "
            f"At {t} seconds, what velocity should its sensor show at that instant, and why?")


def build_supported_pair(adapter: ConceptAdapter, scenario: Any, answer: str,
                         *, transfer: bool) -> Pair:
    base = adapter.build_predefined_pair()
    if isinstance(scenario, Gradient):
        application = _osmosis_prompt(scenario)
        stem = ("Which process moves water through a selective membrane toward the more concentrated sugar solution?"
                if transfer else
                "Which term describes net water movement across a selectively permeable membrane due to a solute gradient?")
        options = ["evaporation", "filtration"]
    elif isinstance(scenario, Motion):
        application = _motion_prompt(scenario)
        stem = ("Which term describes the slope of the tangent to a position-time graph at a given instant?"
                if transfer else
                "Which term names the instantaneous rate of change of position with respect to time?")
        options = ["integral", "mean"]
    elif adapter.concept_id == "ohms_law":
        from .ohms_law import _ohm_canonical_prompt

        application = _ohm_canonical_prompt(scenario)
        stem = (
            "Which law relates voltage, current, and resistance in an ohmic resistor at constant temperature?"
            if transfer else
            "Which law states that at constant temperature, current through an ohmic resistor is directly proportional to voltage?"
        )
        options = ["Hooke's law", "conservation of energy"]
    elif adapter.concept_id == "limiting_reactant":
        from .limiting_reactant import _reaction_canonical_prompt

        application = _reaction_canonical_prompt(scenario)
        stem = (
            "Which term names the reactant that runs out first and controls the amount of product?"
            if transfer else
            "Which term describes the reactant that is completely consumed first and limits product formed?"
        )
        options = ["excess reactant", "catalyst"]
    else:
        raise ValueError(f"Unsupported deterministic scenario for {adapter.concept_id}")
    options.insert(int(scenario_fingerprint(scenario), 16) % 3, base.term)
    choices = " ".join(f"{label}) {option}" for label, option in zip("ABC", options))
    return Pair.model_validate(dict(base.model_dump(), scenario=scenario, application=application,
                                    expected_application=answer, terminology=f"{stem} {choices}"))


def _derivative_canonical_expected(scenario: Motion) -> str | None:
    if scenario.a == 0 and scenario.b == 0:
        return None
    _, t, pos, vel, _, eq_plain, deriv_plain, _, _ = _motion_metrics(scenario)
    vel_sign = f"+{vel}" if vel > 0 else str(vel)
    return (
        f"For {eq_plain}, the derivative is dx/dt = {deriv_plain}. "
        f"At t = {t} s, instantaneous velocity is {vel_sign} m/s "
        f"(tangent slope, not position {pos} m or average velocity)."
    )


def _derivative_offline_transfer(scenario: Motion, candidate: str) -> tuple[str, str | None] | None:
    if scenario.seconds == 6:
        return {
            "2t at 6 gives +12 m/s": ("correct", None),
            "Position is velocity so 36 m/s": ("incorrect", "distance_as_speed"),
            "+12 m/s": ("partial", None),
        }.get(candidate, ("ambiguous", None))
    return None


# --- Registry & extension points ---

ADAPTERS: dict[str, ConceptAdapter] = {}


def register_adapter(adapter: ConceptAdapter) -> None:
    key = adapter.concept_id
    if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", key) or key in ADAPTERS:
        raise ValueError("Invalid or duplicate adapter concept")
    model = adapter.scenario_type
    if (model not in get_args(Pair.model_fields["scenario"].annotation)
            or not callable(getattr(model, "prediction", None))
            or any(issubclass(model, other.scenario_type) or issubclass(other.scenario_type, model)
                   for other in ADAPTERS.values())):
        raise ValueError("Invalid or ambiguous scenario type")
    ids = set(adapter.misconception_ids)
    aliases = adapter.misconception_aliases
    if (not ids or any(not re.fullmatch(r"[a-z][a-z0-9_]*", name) for name in (*ids, *aliases))
            or len(ids) != len(adapter.misconception_ids) or ids.intersection(aliases)
            or not set(aliases.values()) <= ids):
        raise ValueError("Ambiguous misconception IDs")
    if not adapter.generation_rules or not adapter.generation_rules.strip() or not all(map(callable, (
        adapter.validated_application, adapter.canonical_expected_application,
        adapter.sample_scenario, adapter.scientific_key, adapter.entity_patterns,
        adapter.associations_ok, adapter.leaks_prediction, adapter.verify_verdict,
        adapter.build_transfer_pair, adapter.offline_transfer_verdict, adapter.build_predefined_pair,
        adapter.localized_application, adapter.clarification_application, adapter.clarification_terminology,
    ))):
        raise ValueError("Incomplete scientific adapter")
    ADAPTERS[key] = adapter


register_adapter(
    ConceptAdapter(
        concept_id="osmosis",
        subject="biology",
        title="Biology",
        document=DEMOS["osmosis"],
        scenario_type=Gradient,
        scientific_key=lambda s: (sorted(s.concentrations.values()), s.water_passes,
                                  s.solute_passes, s.equal_pressure),
        entity_patterns=_gradient_entities,
        associations_ok=_gradient_association_ok,
        leaks_prediction=_gradient_leak,
        generation_rules="Use BOTH exact labels verbatim in application and expected_application. "
                         "Use LABEL (N% sugar) for each side. Never substitute left/right.",
        misconception_ids=("reversed_gradient", "solute_crosses"),
        diagram_kind="membrane",
        build_predefined_pair=_osmosis_pair,
        localized_application=_osmosis_localized_application,
        clarification_terminology=_osmosis_clarification_terminology,
        clarification_application=_osmosis_clarification_application,
        passage_excerpt=_osmosis_passage,
        rule_context=lambda _quote: None,
        verify_verdict=_osmosis_verify,
        lesson_excerpts=_osmosis_excerpts,
        focus_prompts=_osmosis_focus_prompts,
        reflection_prompt=_osmosis_reflection,
        term_lesson_text=_osmosis_term_text,
        term_contrasts=_osmosis_contrasts,
        rule_summary=_osmosis_rule,
        extension_exercise=_osmosis_extension,
        build_diagram=_osmosis_diagram,
        build_lesson_blocks=_osmosis_blocks,
        build_transfer_pair=_osmosis_transfer,
        offline_transfer_verdict=_osmosis_offline_transfer,
        validated_application=_osmosis_application,
        canonical_expected_application=_osmosis_canonical_expected,
        sample_scenario=_osmosis_sample_scenario,
    )
)
register_adapter(
    ConceptAdapter(
        concept_id="derivative",
        subject="mathematics",
        title="Mathematics",
        document=DEMOS["derivative"],
        scenario_type=Motion,
        scientific_key=lambda s: (s.a, s.b, s.seconds),
        entity_patterns=lambda s: (rf"(?<!\d){s.seconds}\s*(?:seconds?|s\b)",),
        associations_ok=_motion_association_ok,
        leaks_prediction=_motion_leak,
        generation_rules="Use x(t) = a*t² + b*t + c with Unicode ², ask at N seconds and give velocity in m/s.",
        misconception_ids=("distance_as_speed", "average"),
        diagram_kind="tangent",
        build_predefined_pair=_derivative_pair,
        localized_application=_derivative_localized_application,
        clarification_terminology=_derivative_clarification_terminology,
        clarification_application=_derivative_clarification_application,
        passage_excerpt=_derivative_passage,
        rule_context=_derivative_rule_context,
        verify_verdict=_derivative_verify,
        lesson_excerpts=_derivative_excerpts,
        focus_prompts=_derivative_focus_prompts,
        reflection_prompt=_derivative_reflection,
        term_lesson_text=_derivative_term_text,
        term_contrasts=_derivative_contrasts,
        rule_summary=_derivative_rule,
        extension_exercise=_derivative_extension,
        build_diagram=_derivative_diagram,
        build_lesson_blocks=_derivative_blocks,
        build_transfer_pair=_derivative_transfer,
        offline_transfer_verdict=_derivative_offline_transfer,
        validated_application=_motion_application,
        canonical_expected_application=_derivative_canonical_expected,
        sample_scenario=_derivative_sample_scenario,
        misconception_aliases={
            "confuse_position_with_velocity": "distance_as_speed",
            "divided_position": "average",
        },
    )
)

# Prepared extension points for Phase 5D multi-subject expansion (not active yet).
PLANNED_CONCEPTS: dict[str, PlannedConcept] = {
    "ohms_law": PlannedConcept(
        concept_id="ohms_law",
        subject="physics",
        title="Physics",
        scenario_model="Circuit",
        diagram_kind="circuit",
        core_misconceptions=("voltage_as_current", "inverse_resistance_error"),
    ),
    "limiting_reactant": PlannedConcept(
        concept_id="limiting_reactant",
        subject="chemistry",
        title="Chemistry",
        scenario_model="Stoichiometry",
        diagram_kind="reaction_bars",
        core_misconceptions=("mass_not_moles", "larger_amount_excess_only"),
    ),
    "binary_search": PlannedConcept(
        concept_id="binary_search",
        subject="computer_science",
        title="Computer Science",
        scenario_model="SortedSearch",
        diagram_kind="search_trace",
        core_misconceptions=("linear_scan_steps", "unsorted_array_assumption"),
    ),
    "price_elasticity": PlannedConcept(
        concept_id="price_elasticity",
        subject="economics",
        title="Economics",
        scenario_model="DemandElasticity",
        diagram_kind="demand_curve",
        core_misconceptions=("slope_as_elasticity", "ignore_percentage_change"),
    ),
}


_CANDIDATE_CACHE: dict[str, ConceptAdapter] = {}


def ohms_law_enabled() -> bool:
    """Dev/test-only opt-in gate for candidate Physics (Ohm's law) adapter."""
    env = os.getenv("BRIDGE_ENV", "development").strip().lower()
    if env not in ("development", "test"):
        return False
    if os.getenv("RENDER") or any(
        os.getenv(k, "").strip().lower() in ("production", "prod", "staging")
        for k in ("NODE_ENV", "APP_ENV", "ENVIRONMENT")
    ):
        return False
    return os.getenv("BRIDGE_ENABLE_OHMS_LAW", "").strip().lower() in ("1", "true", "yes")


def limiting_reactant_enabled() -> bool:
    """Dev/test-only opt-in gate for candidate Chemistry (Limiting reactant) adapter."""
    env = os.getenv("BRIDGE_ENV", "development").strip().lower()
    if env not in ("development", "test"):
        return False
    if os.getenv("RENDER") or any(
        os.getenv(k, "").strip().lower() in ("production", "prod", "staging")
        for k in ("NODE_ENV", "APP_ENV", "ENVIRONMENT")
    ):
        return False
    return os.getenv("BRIDGE_ENABLE_LIMITING_REACTANT", "").strip().lower() in ("1", "true", "yes")


def _get_candidate_adapter(concept_id: str) -> ConceptAdapter | None:
    if concept_id == "ohms_law" and ohms_law_enabled():
        if "ohms_law" not in _CANDIDATE_CACHE:
            from .ohms_law import build_ohms_law_adapter
            _CANDIDATE_CACHE["ohms_law"] = build_ohms_law_adapter()
        return _CANDIDATE_CACHE["ohms_law"]
    if concept_id == "limiting_reactant" and limiting_reactant_enabled():
        if "limiting_reactant" not in _CANDIDATE_CACHE:
            from .limiting_reactant import build_limiting_reactant_adapter
            _CANDIDATE_CACHE["limiting_reactant"] = build_limiting_reactant_adapter()
        return _CANDIDATE_CACHE["limiting_reactant"]
    return None


def get_adapter(concept_id: str) -> ConceptAdapter | None:
    if concept_id in ADAPTERS:
        return ADAPTERS[concept_id]
    return _get_candidate_adapter(concept_id)


def adapter_for_scenario(scenario: Any) -> ConceptAdapter | None:
    if scenario is None:
        return None
    for adapter in ADAPTERS.values():
        if isinstance(scenario, adapter.scenario_type):
            return adapter
    if isinstance(scenario, Circuit):
        return _get_candidate_adapter("ohms_law")
    if isinstance(scenario, Reaction):
        return _get_candidate_adapter("limiting_reactant")
    return None


def list_active_concepts() -> tuple[str, ...]:
    return tuple(ADAPTERS)


def canonicalize_misconception(
    adapter_or_concept: ConceptAdapter | str | None,
    error: str | None,
) -> str | None:
    """Map known misconception aliases to canonical adapter IDs; leave unknown IDs unchanged."""
    if not error:
        return None
    adapter = (
        adapter_or_concept
        if isinstance(adapter_or_concept, ConceptAdapter)
        else get_adapter(adapter_or_concept or "")
    )
    if adapter is not None and error in adapter.misconception_aliases:
        return adapter.misconception_aliases[error]
    return error


def misconception_in_pair(pair: Any, error: str | None) -> bool:
    """Return True if error or an alias mapping to error exists in pair.misconceptions."""
    if not error or not getattr(pair, "misconceptions", None):
        return False
    if error in pair.misconceptions:
        return True
    adapter = get_adapter(pair.concept)
    if adapter is None:
        return False
    canonical = canonicalize_misconception(adapter, error)
    return any(
        canonicalize_misconception(adapter, key) == canonical
        for key in pair.misconceptions
    )


def misconception_description(pair: Any, error: str | None) -> str | None:
    """Resolve pair.misconceptions text for canonical or aliased misconception IDs."""
    if not error or not getattr(pair, "misconceptions", None):
        return None
    if error in pair.misconceptions:
        return pair.misconceptions[error]
    adapter = get_adapter(pair.concept)
    if adapter is None:
        return None
    canonical = canonicalize_misconception(adapter, error)
    for key, text in pair.misconceptions.items():
        if canonicalize_misconception(adapter, key) == canonical:
            return text
    return None
