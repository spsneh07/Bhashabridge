"""Candidate Limiting Reactant ConceptAdapter (Chemistry) — INACTIVE until acceptance.

Conforms to the full ``ConceptAdapter`` contract in ``docs/ADAPTER_CONTRACT.md``
without activating Chemistry for normal learners or modifying shared scoring rules.
Register only in isolated tests via ``register_adapter``.
"""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
import re
from typing import Any, Iterable

from .adapters import ConceptAdapter, ScenarioVerdict
from .claims import NEGATED, _QUESTION, assertions, claims
from .content import CANDIDATE_DEMOS
from .diagrams import StoichiometryDiagram
from .materials import FailureKind, Problem
from .questions import RUBRIC, Pair, Reaction

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# 16 scientifically distinct, balanced two-reactant reactions.
# Tuple: (equation, reactant_a, reactant_b, coeff_a, coeff_b, moles_a, moles_b, label)
# Covers A-limiting, B-limiting, exact stoichiometric ties, non-1:1 ratios, and decimals.
_REACTION_POOL: tuple[tuple[str, str, str, int, int, float, float, str], ...] = (
    ("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 3.0, 2.0, "Reaction A"),            # H2 limiting (1.5 < 2)
    ("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 5.0, 2.0, "Reaction B"),            # O2 limiting (2 < 2.5)
    ("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 4.0, 2.0, "Reaction C"),            # Exact tie (2 == 2)
    ("N2 + 3H2 → 2NH3", "N2", "H2", 1, 3, 2.0, 4.5, "Reaction D"),            # H2 limiting (1.5 < 2)
    ("N2 + 3H2 → 2NH3", "N2", "H2", 1, 3, 1.0, 5.0, "Reaction E"),            # N2 limiting (1 < 5/3)
    ("N2 + 3H2 → 2NH3", "N2", "H2", 1, 3, 2.0, 6.0, "Reaction F"),            # Exact tie (2 == 2)
    ("2Na + Cl2 → 2NaCl", "Na", "Cl2", 2, 1, 3.0, 3.0, "Reaction G"),         # Na limiting (1.5 < 3)
    ("2Na + Cl2 → 2NaCl", "Na", "Cl2", 2, 1, 7.0, 2.5, "Reaction H"),         # Cl2 limiting (2.5 < 3.5)
    ("CH4 + 2O2 → CO2 + 2H2O", "CH4", "O2", 1, 2, 3.0, 5.0, "Reaction J"),    # O2 limiting (2.5 < 3)
    ("CH4 + 2O2 → CO2 + 2H2O", "CH4", "O2", 1, 2, 1.5, 4.0, "Reaction K"),    # CH4 limiting (1.5 < 2)
    ("2CO + O2 → 2CO2", "CO", "O2", 2, 1, 7.0, 4.0, "Reaction L"),            # CO limiting (3.5 < 4)
    ("2CO + O2 → 2CO2", "CO", "O2", 2, 1, 6.0, 3.0, "Reaction M"),            # Exact tie (3 == 3)
    ("2Mg + O2 → 2MgO", "Mg", "O2", 2, 1, 3.0, 2.5, "Reaction N"),            # Mg limiting (1.5 < 2.5)
    ("4Fe + 3O2 → 2Fe2O3", "Fe", "O2", 4, 3, 5.0, 4.5, "Reaction P"),         # Fe limiting (1.25 < 1.5)
    ("4Fe + 3O2 → 2Fe2O3", "Fe", "O2", 4, 3, 8.0, 4.5, "Reaction Q"),         # O2 limiting (1.5 < 2)
    ("2SO2 + O2 → 2SO3", "SO2", "O2", 2, 1, 2.5, 2.0, "Reaction R"),          # SO2 limiting (1.25 < 2)
)

_SUBSCRIPT_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_TIE_TOKENS_RE = re.compile(
    r"\b(?:tie|both|neither|equal|exact(?:ly)?|stoichiometric\s+tie|dono[n]?|barabar)\b|दोनों|बराबर|कोई\s+नहीं",
    re.I,
)
_CORRECTION_RE = re.compile(
    r"\b(?:actually|instead|correction|rather|sorry|wait|balki)\b|बल्कि|असल में|माफ़|माफ",
    re.I,
)
_HYPOTHETICAL_RE = re.compile(
    r"\b(?:if|suppose|assume|imagine|what\s+if|agar|maan\s+lo|yadi)\b|अगर|यदि|मान\s+लो",
    re.I,
)
_NEG_RE = re.compile(
    r"\b(?:not|never|no|isn't|is\s+not|nahi|nahin|mat)\b|नहीं|मत",
    re.I,
)


def _local(language: str, en: str, hi: str, hinglish: str) -> str:
    return (en, hi, hinglish)[("en", "hi", "hinglish").index(language)]


def _fmt_frac(val: Fraction) -> str:
    if val.denominator == 1:
        return str(val.numerator)
    return f"{float(val):g}"


def _parse_formula(formula: str) -> Counter[str] | None:
    """Parse a chemical formula (supporting nested parentheses) into element counts."""
    clean = formula.strip().translate(_SUBSCRIPT_DIGITS)
    if not clean or not re.fullmatch(r"[A-Za-z0-9()]+", clean):
        return None
    stack: list[Counter[str]] = [Counter()]
    i = 0
    n = len(clean)
    while i < n:
        ch = clean[i]
        if ch == "(":
            stack.append(Counter())
            i += 1
        elif ch == ")":
            if len(stack) == 1:
                return None
            i += 1
            num_start = i
            while i < n and clean[i].isdigit():
                i += 1
            mult = int(clean[num_start:i]) if i > num_start else 1
            if mult <= 0:
                return None
            group = stack.pop()
            for elem, count in group.items():
                stack[-1][elem] += count * mult
        elif ch.isupper():
            j = i + 1
            while j < n and clean[j].islower():
                j += 1
            elem = clean[i:j]
            num_start = j
            while j < n and clean[j].isdigit():
                j += 1
            count = int(clean[num_start:j]) if j > num_start else 1
            if count <= 0:
                return None
            stack[-1][elem] += count
            i = j
        else:
            return None
    return stack[0] if len(stack) == 1 and stack[0] else None


def _parse_side(side: str) -> list[tuple[int, str, Counter[str]]] | None:
    terms = [t.strip() for t in side.split("+")]
    if not terms or any(not t for t in terms):
        return None
    parsed: list[tuple[int, str, Counter[str]]] = []
    for term in terms:
        match = re.fullmatch(r"(\d*)\s*([A-Za-z0-9₀-₉()]+)", term)
        if not match:
            return None
        coeff = int(match.group(1)) if match.group(1) else 1
        if coeff <= 0:
            return None
        species = match.group(2).translate(_SUBSCRIPT_DIGITS)
        atoms = _parse_formula(species)
        if atoms is None:
            return None
        parsed.append((coeff, species, atoms))
    return parsed


def is_balanced_equation(equation: str) -> bool:
    """Verify exact atom conservation across LHS and RHS of a chemical equation."""
    parts = re.split(r"→|->|=", equation)
    if len(parts) != 2:
        return False
    lhs = _parse_side(parts[0])
    rhs = _parse_side(parts[1])
    if lhs is None or rhs is None:
        return False
    lhs_atoms: Counter[str] = Counter()
    rhs_atoms: Counter[str] = Counter()
    for coeff, _, atoms in lhs:
        for elem, count in atoms.items():
            lhs_atoms[elem] += coeff * count
    for coeff, _, atoms in rhs:
        for elem, count in atoms.items():
            rhs_atoms[elem] += coeff * count
    return bool(lhs_atoms) and lhs_atoms == rhs_atoms


def _reaction_matches_equation(s: Reaction) -> bool:
    if not s.balanced or not is_balanced_equation(s.equation):
        return False
    parts = re.split(r"→|->|=", s.equation)
    lhs = _parse_side(parts[0])
    if lhs is None or len(lhs) != 2:
        return False
    lhs_map = {species.casefold(): coeff for coeff, species, _ in lhs}
    a_key = s.reactant_a.strip().translate(_SUBSCRIPT_DIGITS).casefold()
    b_key = s.reactant_b.strip().translate(_SUBSCRIPT_DIGITS).casefold()
    return (
        a_key != b_key
        and lhs_map.get(a_key) == s.coeff_a
        and lhs_map.get(b_key) == s.coeff_b
    )


def _make_reaction(
    equation: str,
    reactant_a: str,
    reactant_b: str,
    coeff_a: int,
    coeff_b: int,
    moles_a: float,
    moles_b: float,
    label: str,
) -> Reaction:
    return Reaction(
        equation=equation,
        reactant_a=reactant_a,
        reactant_b=reactant_b,
        coeff_a=coeff_a,
        coeff_b=coeff_b,
        moles_a=moles_a,
        moles_b=moles_b,
        reaction_label=label,
        balanced=True,
    )


def _reaction_scientific_key(s: Reaction) -> tuple:
    """Ignore renamed species, reordered reactants, and proportional equation rescaling."""
    g = math.gcd(s.coeff_a, s.coeff_b)
    rc_a = s.coeff_a // g
    rc_b = s.coeff_b // g
    pair_a = (rc_a, str(Fraction(str(s.moles_a))))
    pair_b = (rc_b, str(Fraction(str(s.moles_b))))
    return tuple(sorted((pair_a, pair_b)))


def _reaction_fp(s: Reaction) -> str:
    payload = {"kind": "reaction", "key": _reaction_scientific_key(s)}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:20]


def _reaction_canonical_expected(s: Reaction) -> str | None:
    if not _reaction_matches_equation(s):
        return None
    pred = s.prediction()
    if pred is None:
        return None
    ra = Fraction(str(s.moles_a)) / Fraction(s.coeff_a)
    rb = Fraction(str(s.moles_b)) / Fraction(s.coeff_b)
    ra_s, rb_s = _fmt_frac(ra), _fmt_frac(rb)
    if pred == "tie":
        return (
            f"For {s.reactant_a}: {s.moles_a:g} mol / {s.coeff_a} = {ra_s}. "
            f"For {s.reactant_b}: {s.moles_b:g} mol / {s.coeff_b} = {rb_s}. "
            "Both ratios are equal, so it is an exact stoichiometric tie (both consumed completely)."
        )
    excess = s.reactant_b if pred == s.reactant_a else s.reactant_a
    return (
        f"For {s.reactant_a}: {s.moles_a:g} mol / {s.coeff_a} = {ra_s}. "
        f"For {s.reactant_b}: {s.moles_b:g} mol / {s.coeff_b} = {rb_s}. "
        f"{pred} has the smaller ratio, so {pred} is the limiting reactant and {excess} is in excess."
    )


def _reaction_canonical_prompt(s: Reaction) -> str:
    return (
        f"In {s.reaction_label}, consider the balanced equation {s.equation}. "
        f"You start with {s.moles_a:g} mol of {s.reactant_a} and {s.moles_b:g} mol of {s.reactant_b}. "
        "Which reactant is limiting (or is it an exact stoichiometric tie), and why?"
    )


def _reaction_pair() -> Pair:
    page = CANDIDATE_DEMOS["limiting_reactant"].pages[0]
    scen = _make_reaction(*_REACTION_POOL[0])
    return Pair(
        scenario=scen,
        concept="limiting_reactant",
        application=_reaction_canonical_prompt(scen),
        terminology=(
            "Which term describes the reactant that is completely consumed first and limits product formed? "
            "A) excess reactant B) limiting reactant C) catalyst"
        ),
        expected_application=_reaction_canonical_expected(scen) or "",
        term="limiting reactant",
        variants=["limiting reactant", "limiting reagent"],
        misconceptions={
            "smaller_moles_only": "Chose the reactant with fewer raw moles without dividing by stoichiometric coefficient.",
            "larger_amount_excess_only": "Chose the reactant with more moles as the limiting reactant.",
        },
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=page.text,
    )


def _reaction_localized_application(language: str, s: Reaction | None = None) -> str:
    s = s or _make_reaction(*_REACTION_POOL[0])
    return _local(
        language,
        _reaction_canonical_prompt(s),
        f"{s.reaction_label} में संतुलित समीकरण {s.equation} पर विचार करें। आपके पास {s.moles_a:g} mol {s.reactant_a} और {s.moles_b:g} mol {s.reactant_b} हैं। कौन-सा अभिकारक सीमांत है (या यह सटीक बराबर अनुपात है), और क्यों?",
        f"{s.reaction_label} mein balanced equation {s.equation} dekhein. Aapke paas {s.moles_a:g} mol {s.reactant_a} aur {s.moles_b:g} mol {s.reactant_b} hain. Kaunsa reactant limiting hai (ya exact tie hai), aur kyun?",
    )


def _reaction_clarification_terminology(language: str, _evidence: Any) -> str:
    return _local(
        language,
        "Which single English term names the reactant that runs out first?",
        "जो अभिकारक पहले समाप्त होता है, उसका अंग्रेज़ी नाम क्या है?",
        "Jo reactant pehle khatam hota hai, uska English naam kya hai?",
    )


def _reaction_clarification_application(language: str, status: str) -> str:
    if status == "contradictory":
        return _local(
            language,
            "State one final limiting reactant (or exact tie) and show moles divided by coefficient for each.",
            "एक अंतिम सीमांत अभिकारक (या बराबर अनुपात) बताएँ और प्रत्येक के लिए मोल / गुणांक दिखाएँ।",
            "Ek final limiting reactant (ya exact tie) batayein aur dono ke liye moles / coefficient dikhayein.",
        )
    return _local(
        language,
        "Compare available moles divided by stoichiometric coefficient for both reactants.",
        "दोनों अभिकारकों के लिए उपलब्ध मोल को गुणांक से भाग देकर तुलना करें।",
        "Dono reactants ke liye available moles ko coefficient se divide karke compare karein.",
    )


def _reaction_passage(quote: str, _applied: bool) -> str | None:
    return quote


def _reaction_rule_context(_quote: str) -> str | None:
    return "Compare (available moles / stoichiometric coefficient) for both reactants. Smaller ratio is limiting; equal ratios mean an exact stoichiometric tie."


_MASS_VOL_RE = re.compile(
    r"(?<!\d)\d+(?:\.\d+)?\s*(?:g|grams?|kg|L|mL)\b"
    r"(?!\s*(?:/\s*mol\b|mol\s*(?:⁻¹|\^-1|\*\*-1)))",
    re.I,
)
_TIE_CLAIM = re.compile(
    r"\b(?:tie|equal|barabar)\b|बराबर|"
    r"\bneither\b.{0,32}\blimiting\b|"
    r"\b(?:run|runs|exhausted|consumed|used\s+up)\b.{0,24}\btogether\b|"
    r"(?:एक\s+साथ|ek\s+saath)\s+(?:खत्म|समाप्त|khatam|khatm)|"
    r"(?:both|dono[n]?|दोनों).{0,48}(?:consumed|used\s+up|exhausted|run\s+out|khatam|khatm|खत्म|समाप्त)",
    re.I,
)
_LIMITING_ROLE = (
    r"(?:limiting(?:\s+reactant|\s+reagent)?|"
    r"runs?\s+out\s+first|"
    r"(?:completely\s+)?(?:consumed|used\s+up|exhausted)(?:\s+first)?|"
    r"सीमांत(?:\s+अभिकारक)?|"
    r"पहले\s+(?:खत्म|समाप्त)|"
    r"pehle\s+(?:khatam|khatm))"
)
_EXCESS_ROLE = r"(?:excess(?:\s+reactant)?|left\s+over|remains?|अतिरिक्त(?:\s+अभिकारक)?|शेष|बच|bach\w*)"
_SENTENCE_SPLIT_RE = re.compile(r"\.(?!\d)|[;!।\n]+|(?<=\?)")
_UNCERTAINTY_RE = re.compile(
    r"\b(?:maybe|not\s+sure|perhaps|might\s+be|either|possibly)\b|शायद|पक्का\s+नहीं",
    re.I,
)


def _iter_active_sentences(text: str) -> list[str]:
    active = _CORRECTION_RE.split(text)[-1] if _CORRECTION_RE.search(text) else text
    out: list[str] = []
    for raw in _SENTENCE_SPLIT_RE.split(active):
        s = raw.strip()
        if not s:
            continue
        if _HYPOTHETICAL_RE.search(s):
            continue
        out.append(s)
    return out


def _is_question_sentence(sentence: str) -> bool:
    s = sentence.strip()
    return s.endswith("?") or bool(_QUESTION.search(s))


def _reaction_leak(text: str, s: Reaction) -> bool:
    pred = s.prediction()
    if pred is None:
        return False
    # Strip parenthetical alternative questions like "(or is it an exact tie?)" / "(या यह सटीक बराबर अनुपात है)"
    cleaned = re.sub(r"\(\s*(?:or|ya|या)\s+[^)]*\)", " ", text, flags=re.I)
    if pred == "tie":
        # Check sentence-level BEFORE conjunction splitting so "Both H2 and O2 are consumed" is caught!
        for sent in _SENTENCE_SPLIT_RE.split(cleaned):
            sc = sent.strip()
            if not sc or _is_question_sentence(sc) or _HYPOTHETICAL_RE.search(sc):
                continue
            if NEGATED.search(sc) and not re.search(r"\bneither\b.{0,32}\blimiting\b", sc, re.I):
                continue
            if _TIE_CLAIM.search(sc):
                return True
        return False
    other = s.reactant_b if pred == s.reactant_a else s.reactant_a
    esc_lim = rf"(?<!\w){re.escape(pred)}(?!\w)"
    esc_oth = rf"(?<!\w){re.escape(other)}(?!\w)"
    for sent in _SENTENCE_SPLIT_RE.split(cleaned):
        sc = sent.strip()
        if not sc or _is_question_sentence(sc) or _HYPOTHETICAL_RE.search(sc):
            continue
        # Relative consumption-order disclosure: "H2 is completely consumed before O2."
        if re.search(
            rf"{esc_lim}\s+(?:is\s+|will\s+be\s+)?(?:completely\s+)?(?:consumed|used\s+up|exhausted|finishes?)\s+before\s+{esc_oth}",
            sc,
            re.I,
        ):
            return True
    for clause in assertions(cleaned):
        # General limiting-reactant word order: "The limiting reactant in this reaction is H2."
        if re.search(rf"\blimiting\s+(?:reactant|reagent)\b.{{0,32}}\b(?:is|hai|है)\s+{esc_lim}", clause, re.I):
            return True
        for species, role in ((pred, _LIMITING_ROLE), (other, _EXCESS_ROLE)):
            entity = rf"(?<!\w){re.escape(species)}(?!\w)"
            if re.search(
                rf"{entity}\s+(?:is\s+|will\s+be\s+|remains\s+)?(?:present\s+)?(?:the\s+|in\s+)?{role}|"
                rf"{role}\s+(?:is\s+|hai\s+|है\s+)?{entity}",
                clause,
                re.I,
            ):
                return True
    return False


def _reaction_entity_patterns(s: Reaction) -> Iterable[str]:
    return (
        re.escape(s.equation),
        rf"(?<!\w){re.escape(s.reaction_label)}(?!\w)",
        rf"(?<!\d){re.escape(f'{s.moles_a:g}')}\s*mol(?:es?)?\b",
        rf"(?<!\d){re.escape(f'{s.moles_b:g}')}\s*mol(?:es?)?\b",
    )


def _reaction_associations_ok(text: str, s: Reaction) -> bool:
    norm = text.translate(_DEVANAGARI_DIGITS)
    if _MASS_VOL_RE.search(norm):
        return False
    if s.equation not in norm:
        return False
    for species, moles in ((s.reactant_a, s.moles_a), (s.reactant_b, s.moles_b)):
        m_str = re.escape(f"{moles:g}")
        sp = re.escape(species)
        pat = (
            rf"(?<!\d){m_str}\s*mol(?:es?)?\s+(?:of\s+)?{sp}(?!\w)|"
            rf"(?<!\w){sp}(?!\w)\s*(?:[:=(]\s*|\s+(?:has|have|is|=|के|की|mein|me)\s+)?{m_str}\s*mol(?:es?)?"
        )
        if not re.search(pat, norm, re.I):
            return False
    return True


def _reaction_validated_application(pair: Pair) -> str:
    s = pair.scenario
    if not isinstance(s, Reaction):
        raise Problem(422, "Invalid Chemistry reaction scenario", kind=FailureKind.SEMANTIC)
    if not _reaction_matches_equation(s):
        raise Problem(422, "Unbalanced equation or mismatched reactant coefficients", kind=FailureKind.SEMANTIC)
    pred = s.prediction()
    if pred is None:
        raise Problem(422, "Invalid stoichiometry scenario", kind=FailureKind.SEMANTIC)
    if not _reaction_associations_ok(pair.application, s):
        raise Problem(422, "Reaction prompt quantities, units, or equation mismatch", kind=FailureKind.SEMANTIC)
    if _reaction_leak(pair.application, s):
        raise Problem(422, "Reaction prompt leaks the limiting reactant", kind=FailureKind.SEMANTIC)
    # Validate raw expected_application matches deterministic result before canonicalizing.
    raw_key = pair.expected_application.casefold()
    if pred == "tie":
        if not _TIE_TOKENS_RE.search(raw_key):
            raise Problem(422, "Expected answer misses exact stoichiometric tie", kind=FailureKind.SEMANTIC)
    else:
        esc = re.escape(pred.casefold())
        if not re.search(rf"(?<!\w){esc}(?!\w)", raw_key):
            raise Problem(422, "Expected answer does not name the limiting reactant", kind=FailureKind.SEMANTIC)
    return _reaction_canonical_prompt(s)


def _species_in_clause(clause: str, s: Reaction) -> set[str]:
    found: set[str] = set()
    for sp in (s.reactant_a, s.reactant_b):
        esc = rf"(?<!\w){re.escape(sp)}(?!\w)"
        if re.search(
            rf"{esc}\s*(?:is\s+(?:not\s+)?(?:the\s+)?(?:limiting|completely\s+consumed)|runs?\s+out\s+first|"
            rf"(?:सीमांत|पहले\s+(?:खत्म|समाप्त))|(?:limiting|pehle\s+(?:khatam|khatm)))|"
            rf"\blimiting\s+(?:reactant\s+|reagent\s+)?(?:is\s+(?:not\s+)?|hai\s+|है\s+)?{esc}",
            clause,
            re.I,
        ):
            found.add(sp)
    return found


def _extract_active_claims(text: str, s: Reaction) -> tuple[set[str], set[str]]:
    """Collect asserted and negated limiting-reactant claims from the active segment."""
    asserted: set[str] = set()
    denied: set[str] = set()
    for sent in _iter_active_sentences(text):
        if _is_question_sentence(sent):
            continue
        # Sentence-level tie claim before conjunction splitting ("Both H2 and O2 run out together.")
        if _TIE_CLAIM.search(sent):
            if NEGATED.search(sent) and not re.search(r"\bneither\b.{0,32}\blimiting\b", sent, re.I):
                denied.add("tie")
            else:
                asserted.add("tie")
        for clause, is_neg in claims(sent):
            dest = denied if is_neg else asserted
            dest.update(_species_in_clause(clause, s))
    return asserted, denied


def _reaction_verify(scenario: Reaction, obs: Any, text: str | None) -> ScenarioVerdict:
    if not _reaction_matches_equation(scenario):
        return ScenarioVerdict(override="ambiguous", reason="EQUATION_CONFLICT")
    expected = scenario.prediction()
    if expected is None:
        return ScenarioVerdict(override="ambiguous", reason="INVALID_SCENARIO")
    answer = obs.student_answer_span or ""
    body = text or answer
    # Reject incompatible standalone mass/volume units (allowing molar-mass g/mol, g mol⁻¹),
    # while permitting valid explanatory notes (e.g. "16 g cannot be used without molar mass").
    if _MASS_VOL_RE.search(answer) or _MASS_VOL_RE.search(obs.prediction or ""):
        return ScenarioVerdict(override="contradictory", correct=False, reason="UNIT_CONFLICT")
    for sent in _iter_active_sentences(body):
        if _NEG_RE.search(sent):
            continue
        if re.search(r"\b(?:cannot|can't|without\s+molar\s+mass|nahi|nahin)\b|नहीं|मोलर\s+द्रव्यमान", sent, re.I):
            continue
        if _MASS_VOL_RE.search(sent):
            return ScenarioVerdict(override="contradictory", correct=False, reason="UNIT_CONFLICT")

    # Check uncertainty across the active body (not only the extracted span).
    active_text = _CORRECTION_RE.split(body)[-1] if _CORRECTION_RE.search(body) else body
    if _UNCERTAINTY_RE.search(active_text):
        return ScenarioVerdict(override="ambiguous", reason="UNCERTAIN_BODY")

    pred_raw = (obs.prediction or "").strip()
    target: str | None = None
    if _TIE_TOKENS_RE.search(pred_raw):
        target = "tie"
    else:
        for sp in (scenario.reactant_a, scenario.reactant_b):
            if re.search(rf"(?<!\w){re.escape(sp)}(?!\w)", pred_raw, re.I):
                target = sp
                break
    if target is None:
        return ScenarioVerdict(override="ambiguous", reason="PREDICTION_PARSE")

    asserted, denied = _extract_active_claims(body, scenario)
    # If a learner gave only a bare prediction token (no verb clause), allow it only if not negated.
    if not asserted and not denied:
        return ScenarioVerdict(correct=target.casefold() == expected.casefold())
    # Never award credit if the target prediction was negated or absent from active assertions.
    if target in denied or target not in asserted:
        return ScenarioVerdict(override="ambiguous", reason="INACTIVE_CLAIM")
    # Competing active claims or stale extracted prediction vs active correction → contradictory.
    if asserted != {target}:
        return ScenarioVerdict(override="contradictory", reason="COMPETING_CLAIMS")

    return ScenarioVerdict(correct=target.casefold() == expected.casefold())


def _reaction_excerpts(text: str) -> dict[str, str]:
    return {"rule": text, "example": text, "terms": text}


def _reaction_focus_prompts(language: str, scenario: Reaction | None = None) -> dict[str, str]:
    s = scenario or _make_reaction(*_REACTION_POOL[0])
    return {
        "smaller_moles_only": _local(
            language,
            f"Raw moles alone can mislead. Divide each amount by its coefficient in {s.equation}: {s.moles_a:g}/{s.coeff_a} vs {s.moles_b:g}/{s.coeff_b}.",
            f"केवल मोल की संख्या भ्रामक हो सकती है। {s.equation} में प्रत्येक मात्रा को गुणांक से भाग दें: {s.moles_a:g}/{s.coeff_a} बनाम {s.moles_b:g}/{s.coeff_b}।",
            f"Sirf raw moles misleading ho sakte hain. {s.equation} mein dono ko coefficient se divide karein: {s.moles_a:g}/{s.coeff_a} vs {s.moles_b:g}/{s.coeff_b}.",
        ),
        "larger_amount_excess_only": _local(
            language,
            "The reactant with the larger ratio is in excess, not limiting. Check which ratio runs out first.",
            "जिस अभिकारक का अनुपात अधिक होता है वह अतिरिक्त (excess) होता है, सीमांत नहीं। देखें कौन पहले समाप्त होगा।",
            "Jis reactant ka ratio zyada hota hai woh excess mein hota hai, limiting nahi. Dekhein kaun pehle khatam hoga.",
        ),
    }


def _reaction_reflection(language: str, scenario: Reaction | None = None) -> str:
    s = scenario or _make_reaction(*_REACTION_POOL[0])
    return _local(
        language,
        f"If you doubled the available moles of {s.reactant_a} in {s.reaction_label}, would the limiting reactant change?",
        f"यदि {s.reaction_label} में {s.reactant_a} के मोल दोगुने कर दिए जाएँ, तो क्या सीमांत अभिकारक बदलेगा?",
        f"Agar {s.reaction_label} mein {s.reactant_a} ke moles double kar diye jayein, toh kya limiting reactant badlega?",
    )


def _reaction_term_text(language: str) -> str:
    return _local(
        language,
        "The English term for the reactant consumed completely first is limiting reactant.",
        "जो अभिकारक पहले पूरी तरह समाप्त होता है, उसका अंग्रेज़ी नाम limiting reactant है।",
        "Jo reactant pehle poori tarah khatam hota hai, uska English naam limiting reactant hai.",
    )


def _reaction_contrasts(language: str) -> dict[str, str]:
    return {
        "excess reactant": _local(
            language,
            "The excess reactant is left over after the limiting reactant runs out.",
            "सीमांत अभिकारक समाप्त होने के बाद जो बच जाता है उसे excess reactant कहते हैं।",
            "Limiting reactant khatam hone ke baad jo bachta hai use excess reactant kehte hain.",
        ),
    }


def _reaction_rule(language: str) -> str:
    return _local(
        language,
        "Divide available moles by stoichiometric coefficient for each reactant. The smaller ratio is limiting; equal ratios mean a tie.",
        "प्रत्येक अभिकारक के उपलब्ध मोल को गुणांक से भाग दें। छोटा अनुपात सीमांत है; समान अनुपात बराबर स्थिति है।",
        "Har reactant ke available moles ko coefficient se divide karein. Chhota ratio limiting hai; equal ratios exact tie hai.",
    )


def _reaction_extension(language: str, scenario: Reaction | None = None) -> str:
    s = scenario or _make_reaction(*_REACTION_POOL[0])
    return _local(
        language,
        f"How many moles of the excess reactant remain after the reaction in {s.reaction_label} completes?",
        f"{s.reaction_label} में अभिक्रिया पूरी होने के बाद अतिरिक्त अभिकारक के कितने मोल शेष बचेंगे?",
        f"{s.reaction_label} mein reaction complete hone ke baad excess reactant ke kitne moles bachenge?",
    )


def _reaction_diagram(scenario: Reaction) -> StoichiometryDiagram:
    return StoichiometryDiagram(scenario=scenario)


def _reaction_blocks(
    mode: str, language: str, setting: str, scenario: Reaction | None = None
) -> tuple[list[tuple[str, str, str, str | None]], dict[str, Any]]:
    s = scenario or _make_reaction(*_REACTION_POOL[0])
    ra = _fmt_frac(Fraction(str(s.moles_a)) / Fraction(s.coeff_a))
    rb = _fmt_frac(Fraction(str(s.moles_b)) / Fraction(s.coeff_b))
    pred = s.prediction() or s.reactant_a
    result_text = (
        _local(language, "exact stoichiometric tie", "सटीक बराबर अनुपात", "exact stoichiometric tie")
        if pred == "tie"
        else pred
    )
    tr = lambda *args: _local(language, *args)
    if mode == "story":
        return (
            [
                (
                    setting
                    + tr(
                        f", Priya measures {s.moles_a:g} mol of {s.reactant_a} and {s.moles_b:g} mol of {s.reactant_b} for {s.equation}.",
                        f" में प्रिया {s.equation} के लिए {s.moles_a:g} mol {s.reactant_a} और {s.moles_b:g} mol {s.reactant_b} लेती है।",
                        f" mein Priya {s.equation} ke liye {s.moles_a:g} mol {s.reactant_a} aur {s.moles_b:g} mol {s.reactant_b} leti hai.",
                    ),
                    "example",
                    "illustration",
                    None,
                ),
                (
                    tr(
                        f"Instead of comparing raw moles, she computes {s.reactant_a}: {ra} and {s.reactant_b}: {rb}.",
                        f"सीधे मोल की तुलना करने के बजाय वह {s.reactant_a}: {ra} और {s.reactant_b}: {rb} निकालती है।",
                        f"Raw moles compare karne ke bajaye woh {s.reactant_a}: {ra} aur {s.reactant_b}: {rb} nikalti hai.",
                    ),
                    "rule",
                    "fact",
                    None,
                ),
                (
                    tr(
                        f"Conclusion: {result_text}.",
                        f"निष्कर्ष: {result_text}।",
                        f"Conclusion: {result_text}.",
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
                        "Compare the bars together with each species' coefficient in the balanced equation.",
                        "संतुलित समीकरण में गुणांक के साथ दोनों बार की तुलना करें।",
                        "Balanced equation ke coefficient ke saath dono bars ko compare karein.",
                    ),
                    "example",
                    "illustration",
                    None,
                ),
                (
                    tr(
                        "A taller bar is not always excess when its coefficient is larger.",
                        "बड़ा गुणांक होने पर लंबा बार हमेशा अतिरिक्त नहीं होता।",
                        "Bada coefficient hone par lamba bar hamesha excess nahi hota.",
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
                    f"Step 1: Check the balanced equation {s.equation}.",
                    f"चरण 1: संतुलित समीकरण {s.equation} जाँचें।",
                    f"Step 1: Balanced equation {s.equation} check karein.",
                ),
                "rule",
                "fact",
                None,
            ),
            (
                tr(
                    f"Step 2: Divide moles by coefficients: {s.reactant_a} = {ra}, {s.reactant_b} = {rb}.",
                    f"चरण 2: मोल को गुणांक से भाग दें: {s.reactant_a} = {ra}, {s.reactant_b} = {rb}।",
                    f"Step 2: Moles ko coefficients se divide karein: {s.reactant_a} = {ra}, {s.reactant_b} = {rb}.",
                ),
                "rule",
                "fact",
                None,
            ),
            (
                tr(
                    f"Step 3: Smaller ratio runs out first → {result_text}.",
                    f"चरण 3: छोटा अनुपात पहले समाप्त होता है → {result_text}।",
                    f"Step 3: Chhota ratio pehle khatam hota hai → {result_text}.",
                ),
                "rule example",
                "worked",
                None,
            ),
        ],
        {},
    )


def _reaction_transfer(pair: Pair, language: str) -> Pair:
    scen = _make_reaction(*_REACTION_POOL[3])  # N2 + 3H2 -> 2NH3
    if isinstance(pair.scenario, Reaction) and _reaction_fp(pair.scenario) == _reaction_fp(scen):
        scen = _make_reaction(*_REACTION_POOL[6])  # 2Na + Cl2 -> 2NaCl
    prompt = _local(
        language,
        _reaction_canonical_prompt(scen),
        f"{scen.reaction_label} में संतुलित समीकरण {scen.equation} के लिए आपके पास {scen.moles_a:g} mol {scen.reactant_a} और {scen.moles_b:g} mol {scen.reactant_b} हैं। सीमांत अभिकारक कौन-सा है, और क्यों?",
        f"{scen.reaction_label} mein balanced equation {scen.equation} ke liye {scen.moles_a:g} mol {scen.reactant_a} aur {scen.moles_b:g} mol {scen.reactant_b} hain. Limiting reactant kaunsa hai, aur kyun?",
    )
    return pair.model_copy(
        update={
            "scenario": scen,
            "application": prompt,
            "expected_application": _reaction_canonical_expected(scen) or "",
        }
    )


def _reaction_offline_transfer(scenario: Reaction, answer: str) -> tuple[str, str | None] | None:
    expected = scenario.prediction()
    if expected is None:
        return None
    if re.search(r"(?<!\d)\d+(?:\.\d+)?\s*(?:g|grams?|kg|L|mL)\b", answer, re.I):
        return ("contradictory", None)
    if expected == "tie":
        if _TIE_TOKENS_RE.search(answer):
            return ("correct", None)
        return ("incorrect", "smaller_moles_only")
    if re.search(rf"(?<!\w){re.escape(expected)}(?!\w)", answer, re.I):
        return ("correct", None)
    other = scenario.reactant_b if expected == scenario.reactant_a else scenario.reactant_a
    if re.search(rf"(?<!\w){re.escape(other)}(?!\w)", answer, re.I):
        moles_exp = scenario.moles_a if expected == scenario.reactant_a else scenario.moles_b
        moles_oth = scenario.moles_b if expected == scenario.reactant_a else scenario.moles_a
        if moles_oth < moles_exp:
            return ("incorrect", "smaller_moles_only")
        return ("incorrect", "larger_amount_excess_only")
    return ("ambiguous", None)


_REACTION_CURSOR = 0


def _reaction_sample_scenario(
    exclude_fingerprints: Iterable[str] = (),
    *,
    advance: bool = False,
) -> Reaction:
    global _REACTION_CURSOR
    from .questions import scenario_fingerprint

    excluded = set(exclude_fingerprints)
    total = len(_REACTION_POOL)
    start = _REACTION_CURSOR
    for i in range(total):
        cand = _make_reaction(*_REACTION_POOL[(start + i) % total])
        if _reaction_fp(cand) not in excluded and scenario_fingerprint(cand) not in excluded:
            if advance:
                _REACTION_CURSOR = (start + i + 1) % total
            return cand
    raise Problem(
        422,
        "No unused limiting reactant scenarios remain in the bounded pool",
        code="scenario_exhausted",
        kind=FailureKind.SEMANTIC,
    )


def build_limiting_reactant_adapter() -> ConceptAdapter:
    """Build the inactive candidate Limiting Reactant ConceptAdapter."""
    return ConceptAdapter(
        concept_id="limiting_reactant",
        subject="chemistry",
        title="Chemistry",
        document=CANDIDATE_DEMOS["limiting_reactant"],
        scenario_type=Reaction,
        scientific_key=_reaction_scientific_key,
        entity_patterns=_reaction_entity_patterns,
        associations_ok=_reaction_associations_ok,
        leaks_prediction=_reaction_leak,
        generation_rules=(
            "Use a balanced two-reactant chemical equation with positive mole (mol) amounts. "
            "Bind each reactant to its own moles and coefficient; never leak the limiting reactant."
        ),
        misconception_ids=("smaller_moles_only", "larger_amount_excess_only"),
        diagram_kind="stoichiometry",
        build_predefined_pair=_reaction_pair,
        localized_application=_reaction_localized_application,
        scenario_application=_reaction_localized_application,
        clarification_terminology=_reaction_clarification_terminology,
        clarification_application=_reaction_clarification_application,
        passage_excerpt=_reaction_passage,
        rule_context=_reaction_rule_context,
        verify_verdict=_reaction_verify,
        lesson_excerpts=_reaction_excerpts,
        focus_prompts=_reaction_focus_prompts,
        reflection_prompt=_reaction_reflection,
        term_lesson_text=_reaction_term_text,
        term_contrasts=_reaction_contrasts,
        rule_summary=_reaction_rule,
        extension_exercise=_reaction_extension,
        build_diagram=_reaction_diagram,
        build_lesson_blocks=_reaction_blocks,
        build_transfer_pair=_reaction_transfer,
        offline_transfer_verdict=_reaction_offline_transfer,
        validated_application=_reaction_validated_application,
        canonical_expected_application=_reaction_canonical_expected,
        sample_scenario=_reaction_sample_scenario,
        misconception_aliases={
            "smaller_amount_only": "smaller_moles_only",
            "ignored_coefficient": "smaller_moles_only",
            "mass_not_moles": "smaller_moles_only",
        },
    )
