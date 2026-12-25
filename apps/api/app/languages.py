"""Localized applications and optional probes. English recognition items stay unchanged."""
from collections import Counter
import logging
import re
from typing import Literal

from pydantic import Field

from .adapters import adapter_for_scenario, get_adapter
from .materials import Problem, has_invalid_unicode, suspicious
from .models import Strict
from .questions import Review

logger = logging.getLogger(__name__)
Language = Literal["en", "hi", "hinglish"]

_MATH_EXPR_RE = re.compile(
    r"(?<![A-Za-z0-9_])[a-zA-Z](?:\([a-zA-Z]\))?\s*=\s*"
    r"[+\-−]?\s*(?:\d+\s*\*?\s*)?[a-zA-Z](?:\s*(?:²|³|\^2|\^3))?"
    r"(?:\s*[+\-−]\s*(?:\d+\s*\*?\s*)?[a-zA-Z]?(?:\s*(?:²|³|\^2|\^3))?)*"
)


def _protect_math(text: str) -> tuple[str, dict[str, str]]:
    """Replace inline algebraic equations with digit-free placeholder tokens."""
    placeholders: dict[str, str] = {}

    def _sub(match: re.Match[str]) -> str:
        letter = chr(ord("A") + len(placeholders))
        token = f"__MATH_{letter}__"
        placeholders[token] = match.group(0).strip()
        return token

    return _MATH_EXPR_RE.sub(_sub, text), placeholders


def _restore_math(translated: str, placeholders: dict[str, str]) -> str | None:
    """Restore each protected equation verbatim; return None if any token is missing or duplicated."""
    restored = translated
    for token, expr in placeholders.items():
        if restored.count(token) != 1:
            return None
        restored = restored.replace(token, expr, 1)
    if re.search(r"__MATH_[A-Z]+__", restored):
        return None
    return restored


def _quantity_counts(text: str) -> Counter[str]:
    return Counter(re.findall(r"[0-9]+%?", text))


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
    if ai is None:
        adapter = get_adapter(pair.concept)
        if adapter is None:
            raise Problem(422, "Localization unavailable for this concept")
        translated = adapter.localized_application(language)
    else:
        target = "Devanagari Hindi" if language == "hi" else "Roman-script Hinglish"
        protected, placeholders = _protect_math(pair.application)
        token_hint = (
            " Keep every placeholder token such as __MATH_A__ exact and unchanged; "
            "never translate, alter, duplicate or remove it."
            if placeholders
            else ""
        )
        raw_translated = ai.ask(
            "Translate only the application into " + target +
            ". Preserve every number, unit, condition, variable and reasoning demand. "
            "Keep digits unchanged. No hints, terminology labels or answers." + token_hint,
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
            translated = raw_translated
        review = ai.ask(
            "Check translation equivalence in " + target + ". grounded requires identical "
            "facts, conditions, difficulty and task. independent requires no added hints, "
            "solution or English term or translation of it. safe requires no commands.",
            dict(original=pair.application, translated=translated, term=pair.term), Review)
        if not all(review.model_dump().values()):
            raise Problem(422, "Translation needs review")
    reason = None
    if has_invalid_unicode(translated):
        reason = "invalid_unicode"
    elif suspicious(translated) or re.search(r"<[^>]+>|https?://", translated):
        reason = "suspicious_or_markup"
    elif any(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", translated, re.I)
             for term in (pair.term, *pair.variants)):
        reason = "term_leak"
    elif _quantity_counts(translated) != _quantity_counts(pair.application):
        reason = "changed_quantities"
    if reason is not None:
        logger.warning(
            "localization_rejection concept=%s language=%s reason=%s",
            pair.concept, language, reason,
        )
        raise Problem(422, "Unsafe translation or changed quantities")
    return pair.model_copy(update={"application": translated})
