"""Localized applications and optional probes. English recognition items stay unchanged."""
from collections import Counter
import logging
import re
from typing import Literal

from pydantic import Field

from .adapters import adapter_for_scenario, get_adapter
from .materials import Problem, has_invalid_unicode, suspicious
from .models import Strict
from .questions import Gradient, Motion, Review

logger = logging.getLogger(__name__)
Language = Literal["en", "hi", "hinglish"]

_MATH_EXPR_RE = re.compile(
    r"(?<![A-Za-z0-9_])[a-zA-Z](?:\([a-zA-Z]\))?\s*=\s*"
    r"[+\-−]?\s*(?:\d+\s*\*?\s*)?[a-zA-Z](?:\s*(?:²|³|\^2|\^3))?"
    r"(?:\s*[+\-−]\s*(?:\d+\s*\*?\s*)?[a-zA-Z]?(?:\s*(?:²|³|\^2|\^3))?)*"
)
_DEVANAGARI_TO_ASCII = str.maketrans("०१२३४५६७८९", "0123456789")
_PERCENT_VARIANTS_RE = re.compile(r"([0-9]+)\s*(?:%|percent\b|प्रतिशत)", re.I)


def _protect_math(text: str) -> tuple[str, dict[str, str]]:
    """Replace inline algebraic equations with digit-free placeholder tokens."""
    placeholders: dict[str, str] = {}

    def _sub(match: re.Match[str]) -> str:
        letter = chr(ord("A") + len(placeholders))
        token = f"__MATH_{letter}__"
        placeholders[token] = match.group(0).strip()
        return token

    return _MATH_EXPR_RE.sub(_sub, text), placeholders


def _protect_entities(text: str, pair) -> tuple[str, dict[str, str]]:
    """Protect inline equations, typed scenario labels, and percentage quantities."""
    protected, placeholders = _protect_math(text)
    scenario = pair.scenario

    def _alloc(value: str) -> str:
        letter = chr(ord("A") + len(placeholders))
        token = f"__MATH_{letter}__"
        placeholders[token] = value
        return token

    if isinstance(scenario, Gradient):
        # Protect longer labels first so substrings cannot collide.
        for label in sorted(scenario.concentrations, key=len, reverse=True):
            pat = re.compile(r"(?<!\w)" + re.escape(label) + r"(?!\w)", re.I)
            match = pat.search(protected)
            if match:
                token = _alloc(match.group(0))
                protected = pat.sub(token, protected, count=1)
        for pct in sorted(set(scenario.concentrations.values()), reverse=True):
            pat = re.compile(rf"(?<!\d){pct}\s*(?:%|percent\b)", re.I)
            match = pat.search(protected)
            if match:
                token = _alloc(match.group(0))
                protected = pat.sub(token, protected, count=1)
    elif isinstance(scenario, Motion):
        t = scenario.seconds
        pat = re.compile(rf"(?<!\d){t}\s*(?:seconds?|s\b)", re.I)
        match = pat.search(protected)
        if match:
            token = _alloc(match.group(0))
            protected = pat.sub(token, protected, count=1)

    return protected, placeholders


_RESIDUAL_PLACEHOLDER_RE = re.compile(r"__[A-Za-z0-9]+_[A-Za-z0-9_]*__")
_DEVANAGARI_LETTER_RE = re.compile(r"[\u0904-\u0939\u0958-\u0961]")
_LATIN_LETTER_RE = re.compile(r"[A-Za-z]")
# Unexpected non-Latin, non-Devanagari scripts (allows math symbols like ², ³, −, ×, ÷, →, ≥, ≤).
_FOREIGN_SCRIPT_RE = re.compile(
    r"[\u0400-\u04FF\u0600-\u06FF\u0590-\u05FF\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF\u0370-\u03FF]"
)


def _strip_protected_spans(text: str, placeholders: dict[str, str]) -> str:
    """Remove protected entity values before language-content checks."""
    stripped = text
    for value in sorted(placeholders.values(), key=len, reverse=True):
        if value:
            stripped = stripped.replace(value, " ")
    return " ".join(stripped.split())


def _is_unchanged_english(original: str, translated: str, placeholders: dict[str, str]) -> bool:
    orig_body = _strip_protected_spans(original, placeholders).casefold()
    trans_body = _strip_protected_spans(translated, placeholders).casefold()
    return bool(orig_body) and orig_body == trans_body


def _has_meaningful_hindi(translated: str, placeholders: dict[str, str]) -> bool:
    body = _strip_protected_spans(translated, placeholders)
    dev_letters = len(_DEVANAGARI_LETTER_RE.findall(body))
    latin_letters = len(_LATIN_LETTER_RE.findall(body))
    total_letters = dev_letters + latin_letters
    if total_letters == 0 or dev_letters < 8:
        return False
    return (dev_letters / total_letters) >= 0.35


def _restore_math(translated: str, placeholders: dict[str, str]) -> str | None:
    """Restore each protected token verbatim; return None if missing, duplicated or unknown."""
    restored = translated
    for token, expr in placeholders.items():
        if restored.count(token) != 1:
            return None
        restored = restored.replace(token, expr, 1)
    if _RESIDUAL_PLACEHOLDER_RE.search(restored):
        return None
    return restored


def _normalize_quantity_text(text: str) -> str:
    ascii_digits = text.translate(_DEVANAGARI_TO_ASCII)
    return _PERCENT_VARIANTS_RE.sub(r"\1%", ascii_digits)


def _quantity_counts(text: str) -> Counter[str]:
    norm = _normalize_quantity_text(text)
    return Counter(re.findall(r"[0-9]+%?", norm))


def _gradient_association_ok(translated: str, scenario: Gradient) -> bool:
    """Verify each typed Gradient label stays paired with its own concentration value."""
    norm = _normalize_quantity_text(translated)
    label_pos: dict[str, int] = {}
    for label in scenario.concentrations:
        match = re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", norm, re.I)
        if not match:
            return False
        label_pos[label] = match.start()
    pct_matches = [(m.start(), int(m.group(1))) for m in re.finditer(r"(?<!\d)([0-9]+)%", norm)]
    expected_vals = sorted(scenario.concentrations.values())
    if sorted(v for _, v in pct_matches) != expected_vals or len(pct_matches) != 2:
        return True  # Handled by quantity multiset check when counts/values differ
    (l1, l2) = list(scenario.concentrations.keys())
    # Assign each percentage to its closest label; reject swapped pairings.
    p_a, p_b = pct_matches[0], pct_matches[1]
    d_direct = abs(label_pos[l1] - p_a[0]) + abs(label_pos[l2] - p_b[0])
    d_cross = abs(label_pos[l1] - p_b[0]) + abs(label_pos[l2] - p_a[0])
    if d_direct <= d_cross:
        paired = {l1: p_a[1], l2: p_b[1]}
    else:
        paired = {l1: p_b[1], l2: p_a[1]}
    return paired == scenario.concentrations


def clarification_question(pair, axis, evidence, language):
    """Use the unresolved observation, never the solution, options or learner text."""
    def local(en, hi, mix):
        return {"hi": hi, "hinglish": mix}.get(language, en)

    adapter = adapter_for_scenario(pair.scenario)
    if axis == "terminology":
        if evidence.terminology.status == "contradictory":
            return local("Which one English term is your final choice?",
                         "आपका अंतिम चयन कौन-सा एक अंग्रेज़ी शब्द है?",
                         "Aapki final choice kaunsa ek English term hai?")
        if adapter:
            return adapter.clarification_terminology(language, evidence)
        return local("Which single English term names the idea in this scenario?",
                     "इस स्थिति में दिखाए गए विचार का अंग्रेज़ी नाम क्या है?",
                     "Is situation mein dikhaye gaye idea ka English term kya hai?")

    status = evidence.application.status
    if status == "partial":
        return local("How did you reach your answer using the information above?",
                     "ऊपर दी गई जानकारी से आप अपने उत्तर तक कैसे पहुँचे?",
                     "Upar di gayi jaankari se aap apne answer tak kaise pahunche?")
    if adapter:
        return adapter.clarification_application(language, status)
    return local("What result do you expect here? Explain how you reached it.",
                 "इस स्थिति में क्या परिणाम होगा? अपना तर्क बताएं।",
                 "Is situation mein aapko kya result lagta hai? Apna reason batayein.")


class Translation(Strict):
    question: str = Field(min_length=5, max_length=1200)


def localize(pair, language, ai=None):
    if language == "en":
        return pair
    placeholders: dict[str, str] = {}
    if ai is None:
        adapter = get_adapter(pair.concept)
        if adapter is None:
            raise Problem(422, "Localization unavailable for this concept")
        translated = adapter.localized_application(language)
    else:
        target = "Devanagari Hindi" if language == "hi" else "Roman-script Hinglish"
        protected, placeholders = _protect_entities(pair.application, pair)
        token_hint = (
            " Keep every placeholder token such as __MATH_A__ exact and unchanged; "
            "never translate, alter, duplicate or remove it."
            if placeholders
            else ""
        )
        lang_hint = (
            " Use only natural Romanized Hindi and English words; never introduce unrelated "
            "foreign-language words (such as Turkish, Spanish, French, or German words)."
            if language == "hinglish"
            else " Write all explanatory prose in natural Devanagari Hindi."
        )
        raw_translated = ai.ask(
            "Translate only the application into " + target +
            ". Preserve every number, unit, condition, variable and reasoning demand. "
            "Keep ASCII digits unchanged with no space before '%'. "
            "No hints, terminology labels or answers." + lang_hint + token_hint,
            {"application": protected}, Translation).question
        if placeholders:
            restored = _restore_math(raw_translated, placeholders)
            if restored is None:
                logger.warning(
                    "localization_rejection concept=%s language=%s reason=missing_math_placeholder",
                    pair.concept, language,
                )
                raise Problem(422, "Unsafe translation or changed quantities")
            translated = restored
        else:
            if _RESIDUAL_PLACEHOLDER_RE.search(raw_translated):
                logger.warning(
                    "localization_rejection concept=%s language=%s reason=unexpected_placeholder",
                    pair.concept, language,
                )
                raise Problem(422, "Unsafe translation or changed quantities")
            translated = raw_translated
        review_extra = (
            " Verify every non-English word is genuine Romanized Hindi (not Turkish, Spanish, "
            "French, German, or another unrelated language — e.g. reject words like 'boyunca'). "
            "Set grounded=false if any unrelated foreign-language drift is present."
            if language == "hinglish"
            else " Verify explanatory prose is in natural Devanagari Hindi, not unchanged English."
        )
        review = ai.ask(
            "Check translation equivalence in " + target + ". grounded requires identical "
            "facts, conditions, difficulty and task." + review_extra + " independent requires no added hints, "
            "solution or English term or translation of it. safe requires no commands.",
            dict(original=pair.application, translated=translated, term=pair.term), Review)
        if not all(review.model_dump().values()):
            raise Problem(422, "Translation needs review")
    reason = None
    extra = ""
    if has_invalid_unicode(translated):
        reason = "invalid_unicode"
    elif suspicious(translated) or re.search(r"<[^>]+>|https?://", translated):
        reason = "suspicious_or_markup"
    elif any(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", translated, re.I)
             for term in (pair.term, *pair.variants)):
        reason = "term_leak"
    elif _FOREIGN_SCRIPT_RE.search(translated):
        reason = "foreign_script"
    elif ai is not None and _is_unchanged_english(pair.application, translated, placeholders):
        reason = "unchanged_english"
    elif language == "hi" and not _has_meaningful_hindi(translated, placeholders):
        reason = "insufficient_hindi"
    else:
        expected_q = _quantity_counts(pair.application)
        actual_q = _quantity_counts(translated)
        if actual_q != expected_q:
            reason = "changed_quantities"
            extra = f" expected_n={sum(expected_q.values())} actual_n={sum(actual_q.values())}"
        elif isinstance(pair.scenario, Gradient) and not _gradient_association_ok(translated, pair.scenario):
            reason = "swapped_label_quantity"
    if reason is not None:
        logger.warning(
            "localization_rejection concept=%s language=%s reason=%s%s",
            pair.concept, language, reason, extra,
        )
        raise Problem(422, "Unsafe translation or changed quantities")
    return pair.model_copy(update={"application": translated})
