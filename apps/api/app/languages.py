"""Localized applications and optional probes. English recognition items stay unchanged."""
import re
from typing import Literal

from pydantic import Field

from .materials import Problem, suspicious
from .models import Strict
from .questions import Gradient, Motion, Review

Language = Literal["en", "hi", "hinglish"]

APPLICATIONS = {
    "osmosis": {
        "hi": "समान दबाव पर एक झिल्ली से केवल पानी गुजर सकता है। A में 1% और B में 5% चीनी है। पानी का शुद्ध बहाव किस दिशा में होगा और क्यों?",
        "hinglish": "Equal pressure par membrane se sirf paani guzar sakta hai. A mein 1% aur B mein 5% sugar hai. Paani ka net flow kis taraf hoga aur kyun?",
    },
    "derivative": {
        "hi": "समय t सेकंड पर वस्तु की स्थिति x=t² मीटर है। 3 सेकंड पर वस्तु कितनी तेज़ और किस दिशा में चल रही है? कारण बताइए।",
        "hinglish": "Time t seconds par object ki position x=t² metres hai. 3 seconds par object kitni tez aur kis direction mein chal raha hai? Reason batao.",
    },
}


def clarification_question(pair, axis, evidence, language):
    """Use the unresolved observation, never the solution, options or learner text."""
    def local(en, hi, mix):
        return {"hi": hi, "hinglish": mix}.get(language, en)

    if axis == "terminology":
        if evidence.terminology.status == "contradictory":
            return local("Which one English term is your final choice?",
                         "आपका अंतिम चयन कौन-सा एक अंग्रेज़ी शब्द है?",
                         "Aapki final choice kaunsa ek English term hai?")
        if isinstance(pair.scenario, Gradient):
            return local("What English term names the water movement in this scenario?",
                         "इस स्थिति में पानी की गति को अंग्रेज़ी में क्या कहते हैं?",
                         "Is situation mein paani ki movement ka English term kya hai?")
        if isinstance(pair.scenario, Motion):
            return local("Which English term names the operation used to find the velocity at that instant?",
                         "उस क्षण का वेग निकालने के लिए इस्तेमाल की गई गणितीय क्रिया का अंग्रेज़ी नाम क्या है?",
                         "Us pal ki velocity nikaalne ke liye use kiye gaye operation ka English term kya hai?")
        return local("Which single English term names the idea in this scenario?",
                     "इस स्थिति में दिखाए गए विचार का अंग्रेज़ी नाम क्या है?",
                     "Is situation mein dikhaye gaye idea ka English term kya hai?")

    status = evidence.application.status
    if status == "partial":
        return local("How did you reach your answer using the information above?",
                     "ऊपर दी गई जानकारी से आप अपने उत्तर तक कैसे पहुँचे?",
                     "Upar di gayi jaankari se aap apne answer tak kaise pahunche?")
    if isinstance(pair.scenario, Motion):
        if status == "contradictory":
            return local("Which signed velocity is your final answer? Include units and explain why.",
                         "आपका अंतिम वेग दिशा और इकाई सहित क्या है? कारण बताएं।",
                         "Aapki final velocity direction aur units ke saath kya hai? Reason batayein.")
        return local("What velocity do you predict at the stated time? Include direction, units and your reasoning.",
                     "दिए गए समय पर वेग क्या होगा? दिशा, इकाई और अपना तर्क बताएं।",
                     "Diye gaye time par velocity kya hogi? Direction, units aur reason batayein.")
    if isinstance(pair.scenario, Gradient):
        if status == "contradictory":
            return local("What is your final prediction for net water flow? Explain your choice.",
                         "पानी के शुद्ध बहाव के बारे में आपका अंतिम अनुमान क्या है? कारण बताएं।",
                         "Net water flow ke liye aapki final prediction kya hai? Reason batayein.")
        return local("What do you predict for net water flow, and why?",
                     "पानी के शुद्ध बहाव के बारे में आपका अनुमान क्या है और क्यों?",
                     "Net water flow ke baare mein aapki prediction kya hai aur kyun?")
    return local("What result do you expect here? Explain how you reached it.",
                 "इस स्थिति में क्या परिणाम होगा? अपना तर्क बताएं।",
                 "Is situation mein aapko kya result lagta hai? Apna reason batayein.")


class Translation(Strict):
    question: str = Field(min_length=5, max_length=1200)


def localize(pair, language, ai=None):
    if language == "en":
        return pair
    if ai is None:
        translated = APPLICATIONS[pair.concept][language]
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
    if (suspicious(translated) or re.search(r"<[^>]+>|https?://", translated)
            or any(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", translated, re.I)
                   for term in (pair.term, *pair.variants))
            or re.findall(r"[0-9]+%?", translated) != re.findall(r"[0-9]+%?", pair.application)):
        raise Problem(422, "Unsafe translation or changed quantities")
    return pair.model_copy(update={"application": translated})
