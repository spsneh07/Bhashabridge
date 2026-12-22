"""Optional recommendations and a separate locked transfer attempt."""
from time import time
from typing import get_args

from .live import Gemini
from .materials import Problem
from .questions import Gradient, Motion
from .teaching import Choice, Format, lesson, local, verified_pack
from .workflow import Session, State, transition, view


def ready(s):
    if s.state != State.INTERVENTION_READY:
        raise Problem(409, "Finish the initial assessment first")


def protect_baseline(s):
    if s.transfer and s.transfer.state != State.INTERVENTION_READY:
        raise Problem(409, "Finish BridgeBack first", code="active_bridgeback")


def stage(s):
    """Return routing information only, including during isolated reassessment."""
    if s.transfer:
        return "complete" if s.transfer.state == State.INTERVENTION_READY else "bridgeback"
    if s.state != State.INTERVENTION_READY:
        return "check"
    if not s.selected:
        return "results"
    if finished(s) and can_start(s):
        return "ready"
    return "lesson" if s.active_lesson else "selected"


def check_snapshot(s):
    """One atomic read. Withhold findings until clarification has been resolved."""
    protect_baseline(s)
    data = dict(state=s.state, language=s.language,
                applicationLocked=s.state not in (State.MATERIAL_READY, State.APPLICATION_PENDING),
                termLocked=s.state in (State.TERMINOLOGY_SUBMITTED, State.DIAGNOSIS_READY,
                                       State.CLARIFICATION_PENDING, State.INTERVENTION_READY),
                clarification="skipped" if s.clarification_skipped else
                "submitted" if s.clarification is not None else
                "pending" if s.state == State.CLARIFICATION_PENDING else "none")
    current = view(s)
    for key in ("question", "clarificationContext"):
        if key in current:
            data[key] = current[key]
    if s.state == State.INTERVENTION_READY:
        details = getattr(s.evidence.application, "details", None)
        data["diagnosis"] = dict(
            responses=dict(application=s.application, terminology=s.terminology,
                           clarification=s.clarification, axis=s.axis),
            reasoning=details.reasoning_quote if details and details.reasoning_present else None,
            misconception=s.pair.misconceptions.get(s.finding.concept.misconception),
            selected=s.selected, format=s.format, readOnly=bool(s.transfer),
            concept=s.finding.concept.score, terminology=s.finding.terminology.score,
            outcome=s.finding.outcome, uncertain=s.finding.outcome == "INCONCLUSIVE",
            evidence=current["evidence"], source=dict(
                id=s.pair.excerpt_id, quote=s.pair.quote, term=s.pair.term),
            recommendation=recommendation(s))
    return data


def recommendation(s):
    ready(s)
    protect_baseline(s)
    suggested = s.finding.intervention
    return dict(recommended="learner_choice" if suggested == "abstain" else suggested,
                choices=get_args(Choice), formats=get_args(Format), enforced=False,
                provisional=True, available=not s.generated, language=s.language)


def select(s, choice, preferred=None):
    ready(s)
    if s.transfer:
        raise Problem(409, "Reassessment already started")
    if choice not in get_args(Choice):
        raise Problem(422, "Unknown support option")
    if s.generated:
        raise Problem(422, "Lessons unavailable for uploaded material")
    if preferred is not None and (choice not in ("concept", "both") or preferred not in get_args(Format)):
        raise Problem(422, "Choose a PersonaClass format")
    if s.selected != choice:
        s.selected, s.format, s.active_lesson = choice, None, None
    if preferred is not None:
        if preferred != s.format:
            s.active_lesson = None
        s.format = preferred
    return progress(s)


def teach(s, mode):
    ready(s)
    if s.transfer or not s.selected:
        raise Problem(409, "Select support before reassessment")
    allowed = {"term_only": {"term_only"}, "concept": set(get_args(Format)),
               "both": {"term_only", *get_args(Format)}, "extension": {"extension"},
               "learner_choice": {"term_only", "extension", *get_args(Format)}}
    if mode not in allowed[s.selected]:
        raise Problem(409, "Change your support choice first")
    if mode not in s.lessons:
        ai = Gemini() if s.live else None
        result = lesson(s, mode, ai)
        result["usage"] = ai.calls if ai else []
        s.lessons[mode] = result
        if ai:
            s.calls = (s.calls + ai.calls)[-20:]
    if mode in get_args(Format):
        s.format = mode
    s.active_lesson = mode
    return s.lessons[mode]


def transfer_pair(s):
    p = verified_pack(s)
    if p.concept == "osmosis":
        prompt = local(s.language,
                       "At equal pressure and temperature, jar X has 4% sugar and jar Y 2%. Only water crosses. Predict net flow and explain.",
                       "समान दबाव और तापमान पर X में 4% और Y में 2% चीनी है। सिर्फ पानी पार होता है। शुद्ध बहाव किस ओर होगा और क्यों?",
                       "Same pressure aur temperature par X mein 4% aur Y mein 2% sugar hai. Sirf paani cross karta hai. Net flow kidhar aur kyun?")
        scenario = Gradient(concentrations={"X": 4, "Y": 2}, equal_pressure=True,
                            water_passes=True, solute_passes=False)
        recognition = "Which term names the net movement of water through a selective membrane due to concentration differences? Filtration, evaporation or osmosis?"
        expected = f"Toward {scenario.prediction()} due to higher impermeant sugar."
    else:
        prompt = local(s.language,
                       "A trolley has position x=t² metres. At 6 seconds find its signed velocity and explain.",
                       "एक ट्रॉली की स्थिति x=t² मीटर है। 6 सेकंड पर दिशा सहित वेग निकालें और कारण बताएं।",
                       "Trolley ki position x=t² metres hai. 6 seconds par signed velocity kya hai aur kyun?")
        scenario = Motion(a=1, b=0, c=0, seconds=6)
        recognition = "Which operation gives instantaneous velocity from position versus time? Mean, derivative or integral?"
        expected = f"Evaluate slope 2t to get +{scenario.prediction()} m/s."
    return p.model_copy(update=dict(application=prompt, terminology=recognition,
                                    scenario=scenario, expected_application=expected))


def can_start(s):
    term = "term_only" in s.lessons
    concept = s.format in s.lessons
    return {"term_only": term, "concept": concept, "both": term and concept,
            "extension": "extension" in s.lessons, "learner_choice": bool(s.lessons)}.get(s.selected, False)


def bridge(s, action, answer=""):
    ready(s)
    if action == "start":
        if s.transfer or not finished(s) or not can_start(s):
            raise Problem(409, "Complete selected support once before BridgeBack")
        child = Session(transfer_pair(s), s.live, language=s.language)
        transition(child, "start")
        s.transfer = child
    elif s.transfer:
        transition(s.transfer, action, answer)
    else:
        raise Problem(409, "Start BridgeBack first")
    return progress(s)


def scores(s):
    if not s or s.state != State.INTERVENTION_READY:
        return None
    return dict(concept=s.finding.concept.score, terminology=s.finding.terminology.score,
                provisional=s.finding.outcome, clarification_used=s.clarification is not None,
                clarification_skipped=s.clarification_skipped)


def outcomes(s):
    ready(s)
    protect_baseline(s)
    child = s.transfer
    final = scores(child)
    return dict(initial=scores(s), final=final, selected=s.selected, format=s.format,
                language=s.language, viewed=list(s.lessons), completed=final is not None,
                elapsed_seconds=round(max(0, ((child.finished if final else time()) - s.started)), 2),
                interpretation="Observed scores only. No causal inference.")


def progress(s):
    if s.state != State.INTERVENTION_READY:
        return dict(stage="baseline", assessment=view(s), language=s.language)
    if s.transfer and not scores(s.transfer):
        return dict(stage="bridgeback", assessment=view(s.transfer), language=s.language)
    return dict(stage="complete" if s.transfer else "support", assessment=view(s),
                recommendation=recommendation(s), lessons=s.lessons, outcomes=outcomes(s),
                can_start=not s.transfer and finished(s) and can_start(s))


def activity(mode):
    return "concept" if mode in get_args(Format) else mode


def finished(s):
    if s.selected == "learner_choice":
        return bool(s.active_lesson and activity(s.active_lesson) in s.finished_lessons)
    required = ["concept", "term_only"] if s.selected == "both" else [s.selected]
    return all(item in s.finished_lessons for item in required)


def finish(s, mode):
    ready(s)
    if s.transfer or not s.selected or not mode or mode != s.active_lesson or mode not in s.lessons:
        raise Problem(409, "Open the current lesson first")
    item = activity(mode)
    if s.selected == "both" and item == "term_only" and "concept" not in s.finished_lessons:
        raise Problem(409, "Finish conceptual support first")
    if item not in s.finished_lessons:
        s.finished_lessons.append(item)


def workspace(s):
    """Return only the active lesson or fresh question, never the full progress record."""
    ready(s)
    if s.transfer:
        if s.transfer.state == State.INTERVENTION_READY:
            return dict(stage="complete")
        return dict(stage="bridgeback", assessment=check_snapshot(s.transfer))
    if not s.selected:
        raise Problem(409, "Choose support first")
    pair = verified_pack(s)
    current = s.lessons.get(s.active_lesson)
    return dict(stage="support", selected=s.selected, language=s.language,
                term=pair.term, format=s.format, lesson=current, cached=list(s.lessons),
                completed=s.finished_lessons, canStart=finished(s) and can_start(s),
                original=s.application, clarification=s.clarification if s.axis == "application" else None,
                terminology=s.terminology)
