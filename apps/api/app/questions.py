import json
import logging
import re
import unicodedata
from enum import Enum
from fractions import Fraction
from hashlib import sha256
from typing import Annotated, Iterable, Literal

logger = logging.getLogger(__name__)

from pydantic import Field, create_model

from .content import DEMOS
from .live import GenerationTrace, current_trace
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


class Circuit(Strict):
    # Ohm's law: V = I * R under constant resistance and temperature.
    voltage_v: Annotated[int, Field(ge=-240, le=240)]
    current_a: Annotated[float, Field(ge=-50, le=50)]
    resistance_ohm: Annotated[int, Field(gt=0, le=1000)]
    unknown: Literal["voltage", "current", "resistance"] = "current"
    constant_temperature: bool = True
    circuit_label: Text = "Circuit A"

    def prediction(self) -> str | None:
        if not self.constant_temperature or self.resistance_ohm <= 0:
            return None
        if self.unknown == "resistance" and self.voltage_v == 0:
            return None
        expected_i = Fraction(self.voltage_v, self.resistance_ohm)
        actual_i = Fraction(str(self.current_a))
        if abs(actual_i - expected_i) > Fraction(1, 1000):
            return None
        if self.unknown == "current":
            val = expected_i
        elif self.unknown == "voltage":
            val = Fraction(self.voltage_v)
        else:
            val = Fraction(self.resistance_ohm)
        if val.denominator == 1:
            return str(val.numerator)
        return f"{float(val):g}"


class Reaction(Strict):
    # Balanced chemical reaction with exactly two reactants and positive mole quantities.
    equation: Text
    reactant_a: Text
    reactant_b: Text
    coeff_a: Annotated[int, Field(gt=0, le=20)]
    coeff_b: Annotated[int, Field(gt=0, le=20)]
    moles_a: Annotated[float, Field(gt=0, le=1000)]
    moles_b: Annotated[float, Field(gt=0, le=1000)]
    reaction_label: Text = "Reaction A"
    balanced: bool = True

    def prediction(self) -> str | None:
        if (
            not self.balanced
            or self.coeff_a <= 0
            or self.coeff_b <= 0
            or self.moles_a <= 0
            or self.moles_b <= 0
        ):
            return None
        if self.reactant_a.strip().casefold() == self.reactant_b.strip().casefold():
            return None
        ratio_a = Fraction(str(self.moles_a)) / Fraction(self.coeff_a)
        ratio_b = Fraction(str(self.moles_b)) / Fraction(self.coeff_b)
        if ratio_a == ratio_b:
            return "tie"
        return self.reactant_a if ratio_a < ratio_b else self.reactant_b


class Pair(Strict):
    scenario: Gradient | Motion | Circuit | Reaction | None = None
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


class PairRule(Enum):
    CONCEPT_MISMATCH = "concept", "Copy the requested concept exactly."
    EXCERPT_ID_MISMATCH = "excerpt_id", "Copy source.excerpt_id exactly."
    QUOTE_TOO_SHORT = "quote", "Copy a continuous supporting span of at least 40 characters after trimming."
    QUOTE_NOT_VERBATIM = "quote", "Copy source.text verbatim, preserving punctuation, spaces and line breaks."
    TERM_MISSING_IN_QUOTE = "quote", "Include the exact target term and its supporting rule in the source span."
    TERM_NOT_ASCII = "term", "Use only ASCII characters for the English target term."
    TERM_NO_LETTERS = "term", "Include at least one ASCII letter in the target term."
    TERM_MISSING_IN_QUESTION = "terminology", "Include the exact target term as one English option."
    BLANK_VARIANT = "variants", "Remove blank variants and include the target term."
    APPLICATION_TERM_LEAK = "application", "Remove the target term from the application question."
    APPLICATION_VARIANT_LEAK = "variants", "Keep only genuine aliases and exclude them from the application."
    BLANK_APPLICATION = "application", "Supply a nonblank application question."
    BLANK_EXPECTED_APPLICATION = "expected_application", "Supply a nonblank worked application answer."
    BLANK_RUBRIC = "rubric", "Supply nonblank criteria for both dimensions."
    BLANK_MISCONCEPTION = "misconceptions", "Describe each misconception with nonblank text."
    SUSPICIOUS_CONTENT = "pair", "Use neutral scientific wording without instruction-like prefixes."
    MISSING_TARGET = "variants", "Include the exact canonical target term among variants."
    DISTRACTOR_VARIANT = "variants", "Remove all incorrect option texts from the accepted variants."


class PairRejection(Problem):
    def __init__(self, rule: PairRule):
        super().__init__(422, "Unsupported, unsafe or leaking question pair")
        self.rule = rule


def _term_key(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _check_variants(pair: Pair, options: Iterable[str]) -> None:
    target = _term_key(pair.term)
    variants = {_term_key(v) for v in pair.variants}
    if target not in variants:
        raise PairRejection(PairRule.MISSING_TARGET)
    distractors = {_term_key(option) for option in options} - {target}
    if variants & distractors:
        raise PairRejection(PairRule.DISTRACTOR_VARIANT)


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
    if pair.concept != concept:
        raise PairRejection(PairRule.CONCEPT_MISMATCH)
    if pair.excerpt_id != page.excerpt_id:
        raise PairRejection(PairRule.EXCERPT_ID_MISMATCH)
    if len(pair.quote.strip()) < 40:
        raise PairRejection(PairRule.QUOTE_TOO_SHORT)
    if pair.quote not in page.text:
        raise PairRejection(PairRule.QUOTE_NOT_VERBATIM)
    if pair.term.casefold() not in pair.quote.casefold():
        raise PairRejection(PairRule.TERM_MISSING_IN_QUOTE)
    if not pair.term.isascii():
        raise PairRejection(PairRule.TERM_NOT_ASCII)
    if not any(c.isalpha() for c in pair.term):
        raise PairRejection(PairRule.TERM_NO_LETTERS)
    if pair.term.casefold() not in pair.terminology.casefold():
        raise PairRejection(PairRule.TERM_MISSING_IN_QUESTION)
    for index, value in enumerate(terms):
        if not value.strip():
            raise PairRejection(PairRule.BLANK_VARIANT)
        if re.search(r"(?<!\w)" + re.escape(value.strip()) + r"(?!\w)", pair.application, re.I):
            rule = PairRule.APPLICATION_VARIANT_LEAK if index else PairRule.APPLICATION_TERM_LEAK
            raise PairRejection(rule)
    if not pair.application.strip():
        raise PairRejection(PairRule.BLANK_APPLICATION)
    if not pair.expected_application.strip():
        raise PairRejection(PairRule.BLANK_EXPECTED_APPLICATION)
    if not pair.rubric.strip():
        raise PairRejection(PairRule.BLANK_RUBRIC)
    if any(not v.strip() for v in pair.misconceptions.values()):
        raise PairRejection(PairRule.BLANK_MISCONCEPTION)
    if suspicious(pair.model_dump_json()):
        raise PairRejection(PairRule.SUSPICIOUS_CONTENT)


def _canonical_errors(pair, adapter):
    from .adapters import canonicalize_misconception
    errors = {canonicalize_misconception(adapter, k): v for k, v in pair.misconceptions.items()}
    if len(errors) != len(pair.misconceptions) or not errors.keys() <= set(adapter.misconception_ids):
        raise Problem(422, "Unknown or duplicate misconception ID", kind=FailureKind.MISCONCEPTION)
    return errors


_PAIR_CONTRACT = (
    "term: correct English option without letter, ASCII only with at least one ASCII letter. "
    "variants: include the exact target term and only genuine spelling or transliteration equivalents, "
    "never distractors or descriptions. Exclude the term and every variant from application and terminology stem. "
    "misconceptions: map short snake_case IDs to nonblank errors. "
    "rubric: nonblank criteria for both dimensions. Copy concept and excerpt_id exactly. "
    "quote: copy a continuous verbatim substring of source.text, at least 40 characters after trimming, "
    "preserving spaces, punctuation and line breaks exactly. Include the exact target term and the rule "
    "supporting both questions and worked reasoning."
)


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
        from .adapters import get_adapter
        adapter = get_adapter(concept)
        data = dict(concept=concept, source=page.model_dump())
        if adapter:
            data.update(scientific_rules=adapter.generation_rules, misconception_ids=adapter.misconception_ids)
        # The caller owns these identifiers. Constrain generation as well as
        # checking the returned pair before independent grounding review.
        scoped_pair = create_model(
            "SelectedPair", __base__=Pair,
            concept=(Literal[concept], ...), excerpt_id=(Literal[page.excerpt_id], ...))
        pair = ai.ask(
            "Construct a diagnostic pair strictly within source.text. No outside "
            "examples or facts. Use ONLY the scenario and quantities from this page. "
            "Follow scientific_rules and use only listed misconception_ids when supplied. "
            "Include the matching typed scenario where supported. Otherwise null. "
            "application: ask a concrete prediction or calculation AND why, at least 15 characters, ending "
            "with a question mark. Do not provide the solution or technical term. "
            "terminology: a separate English definition question containing all "
            "three options in this same string, formatted 'Which ...? A) ... B) ... C) ...'. "
            "Use three terms found in source.text, including the exact target term. "
            "expected_application: worked answer with reasoning to application ONLY. "
            + _PAIR_CONTRACT + " If inadequate use 'unsupported'.",
            data, scoped_pair)
        check(pair, page, concept)
        # Older source-bound questions also use "stem: first, second or third?".
        question = pair.terminology.strip().removesuffix("?")
        options = re.split(r"(?:^|\s)[ABC]\)\s*", question)[1:]
        if not options:
            options = re.split(r",\s*|\s+or\s+", question.rsplit(":", 1)[-1])
        _check_variants(pair, options)
        if adapter:
            if not isinstance(pair.scenario, adapter.scenario_type) or pair.term.casefold() != concept:
                raise Problem(422, "Scenario does not match concept", kind=FailureKind.SEMANTIC)
            adapter.validated_application(pair)
            pair = pair.model_copy(update={"misconceptions": _canonical_errors(pair, adapter)})
        elif pair.scenario and pair.scenario.prediction() is None:
            raise Problem(422, "Unsupported scenario conditions")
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
    from .adapters import adapter_for_scenario
    adapter = adapter_for_scenario(scenario)
    if not adapter:
        raise Problem(422, "Unsupported scenario", kind=FailureKind.SEMANTIC)
    payload = (adapter.concept_id, adapter.scientific_key(scenario))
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


def validate_dynamic_structure(pair: Pair) -> str:
    """Validate raw fields before returning a safe application for review and display."""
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

    _check_variants(pair, option_texts)
    from .adapters import adapter_for_scenario, get_adapter
    adapter = adapter_for_scenario(pair.scenario)
    selected = get_adapter(pair.concept)
    norm_term = pair.term.casefold().replace("'", "").replace("-", "_").replace(" ", "_")
    if selected and (
        adapter is not selected
        or pair.term.casefold() != selected.concept_id.casefold()
        and norm_term != selected.concept_id.casefold()
    ):
        raise Problem(422, "Scenario does not match concept", kind=FailureKind.SEMANTIC)
    return adapter.validated_application(pair) if adapter else app


# Only fixed identifiers reach logs. Adapter details can contain scenario values.
_REJECTION_RULES = {
    "Question contains invalid or corrupted characters": (
        "pair", "invalid_unicode", "Use valid Unicode without corrupted characters."
    ),
    "Unsafe question metadata or content": (
        "pair", "unsafe_content", "Use safe metadata and omit markup, links and answer keys."
    ),
    "Unknown or duplicate misconception ID": (
        "misconceptions", "invalid_id", "Use distinct misconception IDs from the supplied list."
    ),
    "Application prompt must be a concrete question ending with '?'": (
        "application", "question_format", "End the concrete application question with ? and use at least 15 characters."
    ),
    "Application prompt leaks expected answer": (
        "application", "answer_leak", "Remove the worked answer from the application."
    ),
    "Terminology prompt must be a question": (
        "terminology", "missing_question", "Write a terminology question ending in ? before the options."
    ),
    "Terminology prompt must include exactly A), B) and C) options": (
        "terminology", "option_format", "Use exactly three options in A) first B) second C) third format."
    ),
    "Terminology question stem must be complete, self-contained and free of placeholders": (
        "terminology", "stem_format", "Write a complete stem of at least 20 characters and four English words without placeholders."
    ),
    "Terminology question stem leaks the target term": (
        "terminology", "term_leak", "Remove the target term and aliases from the terminology stem."
    ),
    "Terminology options must be non-empty, distinct and free of placeholders": (
        "terminology", "option_content", "Supply three distinct nonblank options without placeholders."
    ),
    "Terminology options must contain the exact target term exactly once": (
        "terminology", "target_count", "Include the exact target term in exactly one option."
    ),
    "Scenario does not match concept": (
        "scenario", "concept_mismatch", "Match the typed scenario and target term to the selected concept."
    ),
    "Generated scenario mutated required_scenario labels or values": (
        "scenario", "scenario_mutation", "Copy the required scenario without any changes."
    ),
    "Generated scenario duplicates an earlier scenario in this workspace": (
        "scenario", "duplicate", "Use fresh phrasing without changing the required scenario."
    ),
    "Question support uncertain. Choose another section.": (
        "pair", "review_failed", "Ground both independent questions and the worked answer in the exact source quotation."
    ),
}


def _diagnostic(exc):
    if isinstance(exc, PairRejection):
        field, repair = exc.rule.value
        return field, exc.rule.name.lower(), repair
    return _REJECTION_RULES.get(exc.detail, (
        "pair", "adapter_validation", "Follow the supplied scenario, scientific rules and authoritative answer exactly."
    ))


def _log_rejection(trace, attempt, stage, exc):
    field, rule, _ = _diagnostic(exc)
    category = exc.kind if isinstance(exc.kind, FailureKind) else FailureKind.SEMANTIC
    logger.warning(
        "question_rejection id=%s attempt=%d stage=%s category=%s field=%s rule=%s",
        trace.id, attempt, stage, category.value, field, rule,
    )


def _fresh_task(extra_note: str = "") -> str:
    base = (
        "Construct a FRESH, novel diagnostic pair strictly grounded in source.text. "
        "Do NOT repeat standard textbook numbers or previously seen scenarios; vary "
        "the scientific quantities while staying 100% consistent "
        "with the rule in source.text. "
        "Use the supplied typed scenario when present. "
        "application: ask a concrete prediction or calculation AND why, at least 15 characters, ending with '?'. "
        "Do NOT leak the solution, predicted numeric value with units, or technical term. "
        "terminology: a complete, self-contained English definition question stem "
        "of at least 20 characters with at least four English words (each at least two ASCII letters), ending with '?' "
        "(no ellipses, blanks, brackets, or placeholders) followed by exactly three distinct "
        "non-empty options formatted exactly as 'A) first B) second C) third' with no '?' in options. Do NOT repeat or hint at the "
        "target term inside the question stem. Use three terms found in source.text, with the "
        "exact target term appearing once among the three options and two clear distractors. "
        "expected_application: worked answer with reasoning to application ONLY. "
        + _PAIR_CONTRACT
    )
    return base + (" " + extra_note if extra_note else "")


def supported_demo(doc: Document, concept: str) -> bool:
    if concept in ("osmosis", "derivative"):
        return doc == DEMOS[concept]
    from .adapters import get_adapter
    from .content import CANDIDATE_DEMOS
    return (
        concept in CANDIDATE_DEMOS
        and get_adapter(concept) is not None
        and doc == CANDIDATE_DEMOS[concept]
    )


def generate_fresh(
    doc: Document,
    concept: str,
    page_number: int,
    ai,
    *,
    exclude_signatures: Iterable[str] = (),
    exclude_scenarios: Iterable[str] = (),
    max_attempts: int = MAX_GENERATION_ATTEMPTS,
    transfer: bool = False,
) -> Pair:
    """Generate a fresh, validated, source-grounded, non-duplicate Pair with independent live review.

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
    from .adapters import adapter_for_scenario, build_supported_pair, get_adapter
    deterministic = supported_demo(doc, concept)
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
    if concept_adapter and (not isinstance(required_scenario, concept_adapter.scenario_type)
                            or not authoritative_answer or required_scenario.prediction() in (None, "none")):
        raise Problem(422, "Scenario lacks a verified solution", kind=FailureKind.SEMANTIC)
    if deterministic:
        if concept_adapter is None:
            raise Problem(422, "Unsupported scenario", kind=FailureKind.SEMANTIC)
        pair = build_supported_pair(concept_adapter, required_scenario, authoritative_answer, transfer=transfer)
    else:
        scoped_pair = create_model(
            "SelectedPair",
            __base__=Pair,
            concept=(Literal[concept], ...),
            excerpt_id=(Literal[page.excerpt_id], ...),
        )

    trace = current_trace.get() or getattr(ai, "trace", None)
    if not isinstance(trace, GenerationTrace) or not re.fullmatch(r"[0-9a-f]{24}", trace.id):
        trace = GenerationTrace("questions")
    last_error: Problem | None = None
    attempts = 1 if deterministic else max(1, min(max_attempts, MAX_GENERATION_ATTEMPTS))
    for attempt in range(attempts):
        data = {
            "concept": concept,
            "source": page.model_dump(),
            "attempt": attempt + 1,
        }
        if required_scenario is not None:
            data["required_scenario"] = required_scenario.model_dump()
            if authoritative_answer is not None:
                data["authoritative_answer"] = authoritative_answer
        if not deterministic:
            note_parts = []
            if required_scenario is not None:
                note_parts.append(
                    "CRITICAL: Copy `required_scenario` EXACTLY into `scenario` without changing any "
                    "label, concentration, coefficient, condition, or time. "
                    f"{concept_adapter.generation_rules} Copy authoritative_answer exactly as expected_application. "
                    f"Use only these misconception IDs: {', '.join(concept_adapter.misconception_ids)}."
                )
            if transfer:
                note_parts.append(
                    "This is a BridgeBack transfer reassessment. Create a genuinely DIFFERENT "
                    "example with new labels, context, and quantities than the baseline prompt, "
                    "testing the same underlying rule from source.text."
                )
            if seen_sigs or seen_scens:
                note_parts.append(
                    f"Avoid repeating any of the {len(seen_sigs) + len(seen_scens)} previously used "
                    "scenario fingerprints; choose genuinely different phrasing and context."
                )
            if last_error is not None:
                data["retry_reason"] = _diagnostic(last_error)[2]
            pair = ai.ask(_fresh_task(" ".join(note_parts)), data, scoped_pair)
        stage = "raw_validation"
        try:
            if required_scenario is not None and pair.scenario != required_scenario:
                raise Problem(
                    422,
                    "Generated scenario mutated required_scenario labels or values",
                    kind=FailureKind.SEMANTIC,
                )
            check(pair, page, concept)
            if required_scenario is not None:
                pair = pair.model_copy(update={"scenario": required_scenario})
            application = validate_dynamic_structure(pair)
            adapter = adapter_for_scenario(pair.scenario)
            if adapter:
                stage = "canonical_validation"
                canonical = adapter.canonical_expected_application(pair.scenario)
                pair = pair.model_copy(update={"application": application,
                                               "misconceptions": _canonical_errors(pair, adapter),
                                               "expected_application": canonical or pair.expected_application})
                check(pair, page, concept)
            if is_duplicate(pair, seen_sigs, seen_scens):
                raise Problem(
                    422,
                    "Generated scenario duplicates an earlier scenario in this workspace",
                    kind=FailureKind.SEMANTIC,
                )
        except Problem as exc:
            _log_rejection(trace, attempt + 1, stage, exc)
            last_error = exc
            continue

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
            _log_rejection(trace, attempt + 1, "review", last_error)
            continue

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
        transfer=True,
    )
    if pair.excerpt_id != baseline.excerpt_id or pair.term.casefold() != baseline.term.casefold():
        raise Problem(
            422,
            "Transfer question changed source trace or target term",
            kind=FailureKind.EVIDENCE,
        )
    return pair
