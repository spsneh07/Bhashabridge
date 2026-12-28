"""Grounded lesson assembly from a closed multilingual teaching library."""
import logging
from typing import Literal

from .adapters import canonicalize_misconception, get_adapter, misconception_description
from .diagrams import draw
from .materials import FailureKind, Problem, has_invalid_unicode, suspicious
from .models import Strict
from .questions import predefined

log = logging.getLogger("bridge.teaching")
Format = Literal["story", "visual", "steps"]
Choice = Literal["term_only", "concept", "both", "extension", "learner_choice"]


class Plan(Strict):
    source_id: str
    focus: str
    setting: Literal["lab", "project"]
    emphasis: Literal["rule", "contrast"]
    supported: bool


def local(language, en, hi, hinglish):
    return (en, hi, hinglish)[("en", "hi", "hinglish").index(language)]


def is_supported_demo(s) -> bool:
    pair = s.pair
    adapter = get_adapter(pair.concept)
    if adapter is None:
        return False
    page = adapter.document.pages[0]
    if not s.generated:
        original = predefined(pair.concept)
        return pair.model_dump(exclude={"application"}) == original.model_dump(exclude={"application"})
    if s.fresh_demo is False or not (s.live and s.seen_signatures):
        return False
    return (
        pair.excerpt_id == page.excerpt_id
        and len(pair.quote.strip()) >= 40
        and pair.quote in page.text
        and pair.scenario is not None
        and isinstance(pair.scenario, adapter.scenario_type)
        and pair.scenario.prediction() is not None
        and pair.scenario.prediction() != "none"
        and (
            pair.term.casefold() == adapter.concept_id.casefold()
            or pair.term.casefold().replace("'", "").replace("-", "_").replace(" ", "_")
            == adapter.concept_id.casefold()
        )
    )


def verified_pack(s):
    pair = s.pair
    if not is_supported_demo(s):
        raise Problem(422, "No verified lesson or transfer template for this source")
    if any(has_invalid_unicode(v) for v in (pair.application, pair.terminology, pair.expected_application, pair.term, pair.quote)):
        raise Problem(422, "Question contains invalid or corrupted characters", kind=FailureKind.SCHEMA)
    if (s.finding.source_id != pair.excerpt_id or s.evidence.source_quote != pair.quote
            or any(e.source_id != pair.excerpt_id for e in
                   (s.evidence.application, s.evidence.terminology))):
        raise Problem(422, "Evidence belongs to a different source")
    return pair


def plan_for(s, mode, ai, sources):
    error = canonicalize_misconception(s.pair.concept, s.finding.concept.misconception)
    focus = error or "relationship"
    if ai is None:
        if s.live:
            raise Problem(503, "Live generation unavailable")
        return Plan(source_id=s.pair.excerpt_id, focus=focus, setting="lab",
                    emphasis="contrast" if error else "rule", supported=True)
    data = dict(mode=mode, language=s.language, source_id=s.pair.excerpt_id,
                concept=s.pair.concept, excerpts=sources, focus=focus,
                target_error=misconception_description(s.pair, s.finding.concept.misconception),
                worked_application=s.pair.expected_application,
                scenario=s.pair.scenario.model_dump(),
                application_status=s.evidence.application.status,
                term_status=s.evidence.terminology.status)
    task = ("Plan a short college lesson. Choose a lab or project setting and rule or contrast "
            "emphasis appropriate to the evidence. Copy focus and source_id exactly. "
            "Check whether excerpts teach the general governing relationship and refute target_error; "
            "exact numbers from the independently verified scenario or worked_application need not appear in excerpts. "
            "The target_error describes a mistake, never a fact to endorse. "
            "Set supported false only if excerpts lack the general rule or contrast needed to support the correction. "
            "No new facts, markup or learner judgments.")
    for attempt in range(2):
        try:
            result = ai.ask(task, data, Plan)
        except Problem as exc:
            if exc.status != 502 or attempt:
                raise
            data["repair"] = "Invalid schema. Return only the required typed plan fields."
            continue
        if not result.supported:
            log.warning("plan_rejected operation=lesson reason=plan_unsupported concept=%s", s.pair.concept)
            raise Problem(502, "Lesson support uncertain", kind=FailureKind.SEMANTIC)
        bad = [k for k in ("source_id", "focus") if getattr(result, k) != data[k]]
        if not bad:
            return result
        data["repair"] = "Mismatched " + ", ".join(bad) + ". Copy exact supplied identifiers."
    raise Problem(502, "Unverified teaching plan", kind=FailureKind.EVIDENCE)


def excerpts(pair):
    adapter = get_adapter(pair.concept)
    if adapter is None:
        raise Problem(422, "No verified lesson or transfer template for this source")
    page = adapter.document.pages[0]
    if pair.excerpt_id == page.excerpt_id and pair.quote in page.text:
        return adapter.lesson_excerpts(page.text)
    return adapter.lesson_excerpts(pair.quote)


def safe_quote(value):
    return (
        value
        if value and not has_invalid_unicode(value) and not suspicious(value) and "<" not in value and ">" not in value
        else None
    )


def lesson(s, mode, ai=None):
    p = verified_pack(s)
    adapter = get_adapter(p.concept)
    if adapter is None:
        raise Problem(422, "No verified lesson or transfer template for this source")
    error = canonicalize_misconception(p.concept, s.finding.concept.misconception)
    sources = excerpts(p)
    page = adapter.document.pages[0]
    context_text = page.text if (p.excerpt_id == page.excerpt_id and p.quote in page.text) else p.quote
    def tr(*args):
        return local(s.language, *args)

    blocks = []

    def add(text, source="rule", kind="fact", math=None):
        blocks.append(dict(text=text, kind=kind, refs=source.split(), math=math))

    result = dict(mode=mode, objective=p.concept, language=s.language,
                  misconception=error, source_id=p.excerpt_id, context=context_text, sources=sources, blocks=blocks,
                  learner_quote=safe_quote(s.application), clarification=safe_quote(s.clarification),
                  generator=ai.model if ai else "offline-templates")
    result["response_context"] = tr("Your original answer", "आपका मूल उत्तर", "Aapka original answer")
    result["learner_reasoning"] = safe_quote(getattr(getattr(s.evidence.application, "details", None), "reasoning_quote", None))
    if mode in ("story", "visual", "steps"):
        if s.finding.concept.score == 2:
            result["focus_prompt"] = tr("Your explanation fits this example. Try justifying it another way.",
                "आपका तर्क इस उदाहरण से मेल खाता है। अब इसे दूसरे तरीके से समझाएँ।",
                "Aapka logic is example se match karta hai. Ab doosre tareeke se samjhayen.")
        elif s.finding.concept.score == 1:
            result["focus_prompt"] = tr("Your prediction fits. Which condition explains it?",
                "आपका अनुमान सही है। कौन सी शर्त इसकी वजह बताती है?",
                "Prediction sahi hai. Kaunsi condition iski wajah samjhati hai?")
        elif not error or s.finding.outcome == "INCONCLUSIVE":
            result["focus_prompt"] = tr("Compare your explanation with the example. Which detail would you add?",
                "अपने तर्क की उदाहरण से तुलना करें। आप कौन सी बात जोड़ेंगे?",
                "Apne logic ko example se compare karein. Aap kya detail jodenge?")
        else:
            focus = adapter.focus_prompts(s.language, p.scenario).get(error)
            result["focus_prompt"] = focus or tr(
                "Compare your explanation with the example. Which detail would you add?",
                "अपने तर्क की उदाहरण से तुलना करें। आप कौन सी बात जोड़ेंगे?",
                "Apne logic ko example se compare karein. Aap kya detail jodenge?",
            )
        result["reflection"] = adapter.reflection_prompt(s.language, p.scenario)
    if mode == "term_only":
        if s.finding.concept.score == 2:
            result["acknowledgement"] = tr(
                f"Your explanation fits this example. The English term is {p.term}.",
                f"आपका तर्क इस उदाहरण से मेल खाता है। अंग्रेज़ी शब्द {p.term} है।",
                f"Aapka logic is example se match karta hai. English term {p.term} hai.")
        add(adapter.term_lesson_text(s.language))
        contrasts = adapter.term_contrasts(s.language)
        result["contrasts"] = {k: value for k, value in contrasts.items() if k in sources["terms"].lower()}
        result["exercise"] = tr("Recall the English term.", "अंग्रेज़ी शब्द याद करें।", "English term yaad karein.")
        result["refs"] = ["rule", "terms"]
        return result
    rule = adapter.rule_summary(s.language)
    plan = plan_for(s, mode, ai, sources)
    if mode == "extension":
        result["exercise"] = adapter.extension_exercise(s.language, p.scenario)
        result["refs"] = ["rule", "example"]
        return result

    if mode not in ("story", "visual", "steps"):
        raise Problem(422, "Unsupported teaching mode")
    setting = (tr("In a campus lab", "कॉलेज की प्रयोगशाला में", "College lab mein")
               if plan.setting == "lab" else
               tr("For a class project", "कक्षा के प्रोजेक्ट में", "Class project mein"))
    items, extra = adapter.build_lesson_blocks(mode, s.language, setting, p.scenario)
    result.update(extra)
    for text, source, kind, math in items:
        add(text, source, kind, math)
    if mode == "visual":
        diagram = adapter.build_diagram(p.scenario)
        result["visual"] = dict(**draw(diagram, s.language), refs=["rule", "example"])
    elif mode == "steps":
        result["takeaway"] = rule
    return result
