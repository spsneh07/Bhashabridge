import json
import logging
import re
from hashlib import sha256
from typing import Annotated, Iterable, Literal

logger = logging.getLogger(__name__)

from pydantic import Field, create_model

from .content import DEMOS
from .materials import Document, FailureKind, Problem, has_invalid_unicode, suspicious
from .models import Strict
from .synthetic import PACKS

MAX_RECENT_SIGNATURES = 16
MAX_GENERATION_ATTEMPTS = 2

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
    from .adapters import get_adapter
    adapter = get_adapter(key)
    if adapter is None:
        raise KeyError(key)
    return adapter.build_predefined_pair()


def check(pair, page, concept):
    terms = [pair.term, *pair.variants]
    fields = (
        pair.application,
        pair.terminology,
        pair.expected_application,
        pair.term,
        pair.rubric,
        pair.quote,
        *pair.variants,
        *pair.misconceptions.values(),
    )
    if any(has_invalid_unicode(v) for v in fields):
        raise Problem(422, "Question contains invalid or corrupted characters",
                      kind=FailureKind.SCHEMA)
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
        "For Motion, always include explicit velocity units in m/s (e.g., '11 m/s'). "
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


def _normalize_text(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s]+", " ", text.casefold()).split())


def scenario_fingerprint(scenario) -> str | None:
    """Canonical fingerprint of scenario parameters independent of dict key order or wording."""
    if scenario is None:
        return None
    if isinstance(scenario, Gradient):
        # Sort concentration values + conditions so swapping labels A/B with same numbers is distinct
        # only if labels differ, wait: order-independent on dict keys means sorted items.
        payload = {
            "kind": "gradient",
            "concentrations": sorted(scenario.concentrations.items()),
            "water_passes": scenario.water_passes,
            "solute_passes": scenario.solute_passes,
            "equal_pressure": scenario.equal_pressure,
        }
    elif isinstance(scenario, Motion):
        payload = {
            "kind": "motion",
            "a": scenario.a,
            "b": scenario.b,
            "c": scenario.c,
            "seconds": scenario.seconds,
        }
    else:
        payload = scenario.model_dump(mode="json")
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:20]


def scenario_signature(pair: Pair) -> str:
    """Deterministic fingerprint combining concept, normalized prompt and scenario parameters."""
    payload = {
        "concept": pair.concept.strip().casefold(),
        "application": _normalize_text(pair.application),
        "scenario": scenario_fingerprint(pair.scenario),
    }
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:20]


def append_signature(existing: list[str], value: str | None, limit: int = MAX_RECENT_SIGNATURES) -> list[str]:
    """Bounded FIFO list of unique recent signatures/fingerprints."""
    if not value:
        return list(existing[-limit:])
    updated = [item for item in existing if item != value]
    updated.append(value)
    return updated[-limit:]


def is_duplicate(
    pair: Pair,
    seen_signatures: Iterable[str] = (),
    seen_scenarios: Iterable[str] = (),
) -> bool:
    sig = scenario_signature(pair)
    if sig in set(seen_signatures):
        return True
    fp = scenario_fingerprint(pair.scenario)
    return fp is not None and fp in set(seen_scenarios)


def validate_dynamic_structure(pair: Pair, *, require_raw_units: bool = True) -> None:
    """Strict structural, anti-leakage and scientific validation for freshly generated pairs."""
    app = pair.application.strip()
    if len(app) < 15 or not app.endswith("?"):
        raise Problem(422, "Application prompt must be a concrete question ending with '?'",
                      kind=FailureKind.SCHEMA)
    expected = pair.expected_application.strip()
    if len(expected) >= 8 and expected.casefold() in app.casefold():
        raise Problem(422, "Application prompt leaks expected answer", kind=FailureKind.SEMANTIC)

    term_q = pair.terminology.strip()
    if "?" not in term_q:
        raise Problem(422, "Terminology prompt must be a question", kind=FailureKind.SCHEMA)
    first_opt = re.search(r"(?:^|\s)A\)\s*", term_q)
    if not first_opt:
        raise Problem(422, "Terminology prompt must include exactly A), B) and C) options",
                      kind=FailureKind.SCHEMA)
    stem = term_q[:first_opt.start()].strip()
    opt_block = term_q[first_opt.start():].strip()
    if (
        len(stem) < 20
        or not stem.endswith("?")
        or len(re.findall(r"[A-Za-z]{2,}", stem)) < 4
        or re.search(r"\.\.\.|…|_{2,}|\[[^\]]*\]|\b(?:todo|tbd|placeholder|insert|option\s*\d|term\s*\d)\b", stem, re.I)
    ):
        raise Problem(
            422,
            "Terminology question stem must be complete, self-contained and free of placeholders",
            kind=FailureKind.SCHEMA,
        )
    for leak in (pair.term, *pair.variants):
        token = leak.strip()
        if token and re.search(r"(?<!\w)" + re.escape(token) + r"(?!\w)", stem, re.I):
            raise Problem(
                422,
                "Terminology question stem leaks the target term",
                kind=FailureKind.SEMANTIC,
            )
    options = re.findall(r"(?:^|\s)([ABC])\)\s*([^?]+?)(?=(?:\s+[ABC]\)|$))", opt_block)
    if len(options) != 3 or [lbl for lbl, _ in options] != ["A", "B", "C"]:
        raise Problem(422, "Terminology prompt must include exactly A), B) and C) options",
                      kind=FailureKind.SCHEMA)
    option_texts = [body.strip().casefold() for _, body in options]
    if (
        any(not txt or re.search(r"\.\.\.|…|_{2,}|\[[^\]]*\]", txt) for txt in option_texts)
        or len(set(option_texts)) != 3
    ):
        raise Problem(422, "Terminology options must be non-empty, distinct and free of placeholders",
                      kind=FailureKind.SCHEMA)
    target = pair.term.strip().casefold()
    if option_texts.count(target) != 1:
        raise Problem(422, "Terminology options must contain the exact target term exactly once",
                      kind=FailureKind.SCHEMA)

    scenario = pair.scenario
    if isinstance(scenario, Gradient):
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
            logger.warning("dynamic_validation_rejection concept=%s reason=label_mismatch missing=%s", pair.concept, missing_labels)
            raise Problem(422, detail, kind=FailureKind.SEMANTIC)
        missing_pcts = [
            str(pct) for pct in (scenario.concentrations[low], scenario.concentrations[high])
            if not re.search(rf"(?<!\d){pct}(?!\d)", app)
        ]
        if missing_pcts:
            detail = f"Gradient application prompt does not match scenario concentrations (missing: {', '.join(missing_pcts)})"
            logger.warning("dynamic_validation_rejection concept=%s reason=concentration_mismatch missing=%s", pair.concept, missing_pcts)
            raise Problem(422, detail, kind=FailureKind.SEMANTIC)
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
        if reversed_dir or not forward:
            raise Problem(422, "Gradient expected answer must state the correct scenario label direction",
                          kind=FailureKind.SEMANTIC)
        if re.search(
            r"\b(?:toward|towards|to)\s+(?:the\s+)?(?:lower\s+sugar|less\s+sugary|more\s+dilute|lower\s+concentration)\b"
            r"|\bsugar\s+(?:crosses|moves\s+across|passes\s+through)\b",
            norm_exp,
        ):
            raise Problem(422, "Gradient expected answer contains a contradictory osmosis explanation",
                          kind=FailureKind.SEMANTIC)
    elif isinstance(scenario, Motion):
        if (scenario.a == 0 and scenario.b == 0) or not 1 <= scenario.seconds <= 20:
            raise Problem(422, "Motion scenario parameters out of supported range",
                          kind=FailureKind.SEMANTIC)
        pred = scenario.prediction()
        if pred is None:
            raise Problem(422, "Motion scenario has no solvable prediction", kind=FailureKind.SEMANTIC)
        if re.search(rf"(?<![\w.])[+-]?{re.escape(pred)}\s*m\s*/\s*s\b", app, re.I):
            raise Problem(422, "Application prompt leaks predicted velocity", kind=FailureKind.SEMANTIC)
        if scenario.a != 0 and not re.search(r"t\s*(?:²|\^2)", app):
            raise Problem(422, "Motion application prompt is missing the quadratic exponent (t²)",
                          kind=FailureKind.SEMANTIC)
        norm_app = app.replace("−", "-")
        # Verify displayed quadratic (a), linear (b) and constant (c) coefficients match scenario.
        if scenario.a != 0:
            q_match = re.search(r"(?<![\w.])([+-]?\s*\d*)\s*\*?\s*t\s*(?:²|\^2)", norm_app)
            if q_match:
                raw_a = q_match.group(1).replace(" ", "")
                parsed_a = 1 if raw_a in ("", "+") else -1 if raw_a == "-" else int(raw_a)
                if parsed_a != scenario.a:
                    raise Problem(422, "Motion application quadratic coefficient does not match scenario",
                                  kind=FailureKind.SEMANTIC)
        if scenario.b != 0:
            sign_b = r"\+" if scenario.b > 0 else r"-"
            b_pat = (
                rf"(?:{sign_b})\s*t(?!\s*(?:²|\^2)|[a-zA-Z0-9])"
                if abs(scenario.b) == 1
                else rf"(?:{sign_b})\s*{abs(scenario.b)}\s*\*?\s*t(?!\s*(?:²|\^2)|[a-zA-Z0-9])"
            )
            if scenario.b > 0 and scenario.a == 0:
                b_pat = (
                    r"(?<![\w.])(?:\+\s*)?t(?!\s*(?:²|\^2)|[a-zA-Z0-9])"
                    if scenario.b == 1
                    else rf"(?<![\w.])(?:\+\s*)?{scenario.b}\s*\*?\s*t(?!\s*(?:²|\^2)|[a-zA-Z0-9])"
                )
            if not re.search(b_pat, norm_app):
                raise Problem(422, "Motion application linear coefficient does not match scenario",
                              kind=FailureKind.SEMANTIC)
        if scenario.c != 0:
            sign_c = r"\+" if scenario.c > 0 else r"-"
            if not re.search(rf"{sign_c}\s*{abs(scenario.c)}(?!\s*(?:\*?\s*t|\d|s\b|sec|second))", norm_app, re.I):
                raise Problem(422, "Motion application constant term does not match scenario",
                              kind=FailureKind.SEMANTIC)
        if not re.search(rf"(?<!\d){scenario.seconds}(?!\d)", app):
            raise Problem(422, "Motion application prompt does not match scenario time",
                          kind=FailureKind.SEMANTIC)
        norm_exp = expected.replace("−", "-")
        if not re.search(rf"(?<![\w.])[+]?{re.escape(pred)}\b", norm_exp):
            raise Problem(422, "Motion expected answer does not match calculated velocity",
                          kind=FailureKind.SEMANTIC)
        if re.search(r"\b(?:km\s*/\s*h|mph|cm\s*/\s*s|m\s*/\s*s\s*(?:²|\^2))\b", norm_exp, re.I):
            raise Problem(422, "Motion expected answer has incorrect velocity units",
                          kind=FailureKind.SEMANTIC)
        if require_raw_units and not re.search(r"\b(?:m\s*/\s*s|m\s*s(?:⁻¹|\^-1|-1)|metres per second|meters per second)\b", norm_exp, re.I):
            raise Problem(422, "Motion expected answer is missing velocity units",
                          kind=FailureKind.SEMANTIC)


def _fresh_task(extra_note: str = "") -> str:
    base = (
        "Construct a FRESH, novel diagnostic pair strictly grounded in source.text. "
        "Do NOT repeat standard textbook numbers or previously seen scenarios; vary "
        "the scenario context, labels and/or quantities while staying 100% consistent "
        "with the rule in source.text. "
        "scenario: for two sugar solutions give label to percentage concentrations "
        "(unequal integers 0-100), water_passes=true, solute_passes=false, equal_pressure=true. "
        "For position a*t²+b*t+c give integer coefficients a,b,c (not both a and b zero) "
        "and integer seconds (1-20). Otherwise null. "
        "application: ask a concrete prediction or calculation AND why, ending with '?'. "
        "Do NOT leak the solution, predicted numeric value with units, or technical term. "
        "terminology: a complete, self-contained English definition question ending with '?' "
        "(no ellipses, blanks, brackets, or placeholders) followed by exactly three distinct "
        "options formatted as 'A) first B) second C) third'. Do NOT repeat or hint at the "
        "target term inside the question stem. Use three terms found in source.text, with the "
        "exact target term appearing once among the three options and two clear distractors. "
        "expected_application: worked answer with reasoning to application ONLY. "
        "For Motion, always include explicit velocity units in m/s (e.g., '11 m/s'). "
        "term: correct English option without letter. variants: include term itself, "
        "no distractors. misconceptions: map short snake_case IDs to errors. "
        "rubric: criteria for both dimensions. Copy concept and excerpt_id exactly. "
        "quote: copy one continuous source.text span including line breaks exactly "
        "covering both questions and worked reasoning."
    )
    return base + (" " + extra_note if extra_note else "")


def generate_fresh(
    doc: Document,
    concept: str,
    page_number: int,
    ai,
    *,
    exclude_signatures: Iterable[str] = (),
    exclude_scenarios: Iterable[str] = (),
    max_attempts: int = MAX_GENERATION_ATTEMPTS,
    extra_instruction: str = "",
) -> Pair:
    """Generate a fresh, validated, source-grounded, non-duplicate Pair via live AI.

    Never falls back silently to predefined/synthetic scenarios on failure.
    """
    if ai is None:
        raise Problem(
            503,
            "Live question generation unavailable",
            code="provider_configuration",
            kind=FailureKind.CONFIG,
        )
    if page_number > len(doc.pages) or page_number < 1:
        raise Problem(422, "Select a valid source page")
    page = doc.pages[page_number - 1]
    if suspicious(page.text + "\n" + concept) or not concept.strip():
        raise Problem(422, "Source or concept requires review")
    if len(page.text) > 12000:
        raise Problem(422, "Paste a shorter source section")

    seen_sigs = set(exclude_signatures)
    seen_scens = set(exclude_scenarios)
    from .adapters import adapter_for_scenario, get_adapter
    concept_adapter = get_adapter(concept)
    required_scenario = (
        concept_adapter.sample_scenario(seen_scens, advance=True)
        if concept_adapter is not None
        else None
    )
    authoritative_answer = (
        concept_adapter.canonical_expected_application(required_scenario)
        if concept_adapter is not None and required_scenario is not None
        else None
    )
    scoped_pair = create_model(
        "SelectedPair",
        __base__=Pair,
        concept=(Literal[concept], ...),
        excerpt_id=(Literal[page.excerpt_id], ...),
    )

    last_error: Problem | None = None
    for attempt in range(max(1, min(max_attempts, MAX_GENERATION_ATTEMPTS))):
        data = {
            "concept": concept,
            "source": page.model_dump(),
            "attempt": attempt + 1,
        }
        note_parts = []
        if required_scenario is not None:
            data["required_scenario"] = required_scenario.model_dump()
            if authoritative_answer is not None:
                data["authoritative_answer"] = authoritative_answer
            note_parts.append(
                "CRITICAL: Copy `required_scenario` EXACTLY into `scenario` without changing any "
                "label, concentration, coefficient, condition, or time. "
                "For Gradient, use BOTH exact labels from `required_scenario.concentrations` verbatim "
                "in `application` and `expected_application` (never substitute left/right). "
                "For Motion, write the exact equation coefficients and `seconds` using proper Unicode "
                "superscript ² (never control characters)."
            )
        if extra_instruction:
            note_parts.append(extra_instruction)
        if seen_sigs or seen_scens:
            note_parts.append(
                f"Avoid repeating any of the {len(seen_sigs) + len(seen_scens)} previously used "
                "scenario fingerprints; choose genuinely different phrasing and context."
            )
        if last_error is not None:
            data["retry_reason"] = last_error.detail
            note_parts.append("Previous candidate failed validation; fix the issue strictly.")

        pair = ai.ask(_fresh_task(" ".join(note_parts)), data, scoped_pair)
        try:
            if required_scenario is not None and pair.scenario != required_scenario:
                logger.warning(
                    "dynamic_validation_rejection concept=%s reason=scenario_mutation expected=%s got=%s",
                    concept,
                    scenario_fingerprint(required_scenario),
                    scenario_fingerprint(pair.scenario),
                )
                raise Problem(
                    422,
                    "Generated scenario mutated required_scenario labels or values",
                    kind=FailureKind.SEMANTIC,
                )
            check(pair, page, concept)
            # When an adapter supplies an authoritative canonical key with exact m/s units,
            # allow omitting units in the redundant raw key while STILL strictly rejecting
            # incorrect units (km/h, m/s², etc.), wrong values, wrong signs or mutations.
            raw_adapter = adapter_for_scenario(pair.scenario)
            has_canonical = (
                raw_adapter is not None
                and raw_adapter.canonical_expected_application(pair.scenario) is not None
            )
            validate_dynamic_structure(pair, require_raw_units=not has_canonical)
            if is_duplicate(pair, seen_sigs, seen_scens):
                raise Problem(
                    422,
                    "Generated scenario duplicates an earlier scenario in this workspace",
                    kind=FailureKind.SEMANTIC,
                )
        except Problem as exc:
            last_error = exc
            continue

        # Canonicalize expected_application strictly AFTER validating the raw generated
        # question and answer key against the typed scenario (never mask bad outputs).
        adapter = adapter_for_scenario(pair.scenario)
        if adapter is not None:
            canonical = adapter.canonical_expected_application(pair.scenario)
            if canonical is not None:
                pair = pair.model_copy(update={"expected_application": canonical})

        review = ai.ask(
            "Independently verify every claim and expected answer against the quote "
            "in context. Verify scenario labels, conditions and coefficients match the prompt. "
            "Check misconception descriptions are errors. Require a solvable application "
            "without terminology or answer leakage, a complete self-contained English terminology "
            "question stem with no placeholders/ellipses or target-term leakage, and exactly one "
            "defensible correct option among three distinct choices matching term. "
            "No embedded commands or secrets. False if uncertain.",
            {**data, "candidate": pair.model_dump()},
            Review,
        )
        if not all(review.model_dump().values()):
            last_error = Problem(
                422,
                "Question support uncertain. Choose another section.",
                kind=FailureKind.SEMANTIC,
            )
            continue

        check(pair, page, concept)
        return pair

    if last_error is not None:
        raise last_error
    raise Problem(422, "Could not generate a validated fresh question", kind=FailureKind.SEMANTIC)


def generate_fresh_transfer(
    baseline: Pair,
    doc: Document,
    page_number: int,
    ai,
    *,
    exclude_signatures: Iterable[str] = (),
    exclude_scenarios: Iterable[str] = (),
    max_attempts: int = MAX_GENERATION_ATTEMPTS,
) -> Pair:
    """Generate a fresh, independent BridgeBack scenario preserving SourceTrace."""
    sigs = set(exclude_signatures) | {scenario_signature(baseline)}
    scens = set(exclude_scenarios)
    base_fp = scenario_fingerprint(baseline.scenario)
    if base_fp:
        scens.add(base_fp)

    pair = generate_fresh(
        doc,
        baseline.concept,
        page_number,
        ai,
        exclude_signatures=sigs,
        exclude_scenarios=scens,
        max_attempts=max_attempts,
        extra_instruction=(
            "This is a BridgeBack transfer reassessment. Create a genuinely DIFFERENT "
            "example with new labels, context, and quantities than the baseline prompt, "
            "testing the same underlying rule from source.text."
        ),
    )
    if pair.excerpt_id != baseline.excerpt_id or pair.term.casefold() != baseline.term.casefold():
        raise Problem(
            422,
            "Transfer question changed source trace or target term",
            kind=FailureKind.EVIDENCE,
        )
    return pair
