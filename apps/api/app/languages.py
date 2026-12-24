"""Localized applications and optional probes. English recognition items stay unchanged."""
import re
from typing import Literal

from pydantic import Field

from .adapters import adapter_for_scenario, get_adapter
from .materials import Problem, has_invalid_unicode, suspicious
from .models import Strict
from .questions import Review

Language = Literal["en", "hi", "hinglish"]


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
        translated = ai.ask(
            "Translate only the application into " + target +
            ". Preserve every number, unit, condition, variable and reasoning demand. "
            "Keep digits unchanged. No hints, terminology labels or answers.",
            {"application": pair.application}, Translation).question
        review = ai.ask(
            "Check translation equivalence in " + target + ". grounded requires identical "
            "facts, conditions, difficulty and task. independent requires no added hints, "
            "solution or English term or translation of it. safe requires no commands.",
            dict(original=pair.application, translated=translated, term=pair.term), Review)
        if not all(review.model_dump().values()):
            raise Problem(422, "Translation needs review")
    if (has_invalid_unicode(translated)
            or suspicious(translated) or re.search(r"<[^>]+>|https?://", translated)
            or any(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", translated, re.I)
                   for term in (pair.term, *pair.variants))
            or re.findall(r"[0-9]+%?", translated) != re.findall(r"[0-9]+%?", pair.application)):
        raise Problem(422, "Unsafe translation or changed quantities")
    return pair.model_copy(update={"application": translated})
