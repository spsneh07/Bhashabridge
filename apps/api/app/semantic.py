"""Independent observation contracts and server-side evidence checks."""
import re
from fractions import Fraction
from typing import Literal

from pydantic import create_model

from .content import BIO, MATH
from .materials import FailureKind, Problem
from .models import Application, Observation, Strict
from .questions import Gradient, Motion


class Support(Strict):
    source_key: str
    relevant: bool
    supports_rule: bool
    student_answer_span: str | None


class Semantics(Support):
    prediction: str | None
    prediction_correct: bool | None
    reasoning_present: bool
    reasoning_quote: str | None
    reasoning: Literal["correct", "partial", "wrong", "unknown"]
    misconception: str | None
    contradictory: bool
    unsupported_guess: bool


class Recognition(Support):
    status: Literal["correct", "partial", "incorrect", "ambiguous", "contradictory"]


class AppliedEvidence(Application):
    details: Semantics
    source_quote: str
    spans: dict[str, str]


class TermEvidence(Observation):
    details: Recognition
    source_quote: str
    spans: dict[str, str]


def passage(pair, applied):
    # Contiguous definition and context. Avoid unrelated worked results.
    if pair.quote == BIO and pair.term == "osmosis":
        return BIO[BIO.index("A selectively"):BIO.index("For example")].strip()
    if pair.quote == MATH and pair.term == "derivative":
        end = "At 2 seconds" if applied else "For x(t)"
        return MATH[MATH.index("The derivative"):MATH.index(end)].strip()
    body = pair.quote.strip()
    if len(body.split()) < 8 or not re.search(r"[.!?।]", body):
        raise Problem(502, "Source requires definition review", kind=FailureKind.EVIDENCE)
    return body


def destination(raw, labels):
    """Match a complete destination or route, never a substring of a claim."""
    value = " ".join(raw.strip(" .।!").split()).casefold()
    if value == "none":
        return "none"
    for end in labels:
        name = end.casefold()
        if value in {name, f"to {name}", f"toward {name}", f"towards {name}",
                     f"{name} की ओर", f"{name} की तरफ", f"{name} में",
                     f"{name} ki taraf", f"{name} ki or", f"{name} ki aur"}:
            return end
        for start in labels:
            if start != end and re.fullmatch(
                re.escape(start.casefold()) + r"(?:\s+(?:to|से|se)\s+|\s*(?:→|->)\s*)"
                + re.escape(name), value
            ):
                return end
    return None


_NUMBER = r"[+-]?\d{1,12}(?:\.\d{1,8})?"
_SPEED = r"m\s*(?:/\s*s|s(?:⁻¹|\^-1|-1))"
_CORRECTION = re.compile(r"(?:\b(?:correction|i meant|i mean|actually|sudhar)\b|सुधार|मेरा मतलब)\s*[:,]?\s*", re.I)


def number(raw):
    """Bounded signed decimal or a single exact numeric ratio."""
    match = re.fullmatch(rf"({_NUMBER})(?:\s*/\s*({_NUMBER}))?", raw.strip())
    if match:
        denominator = Fraction(match[2] or "1")
        if denominator:
            return Fraction(match[1]) / denominator
    return None


def velocity(raw):
    literal = raw.replace("−", "-").strip().rstrip(".।!")
    literal = re.sub(rf"\s*{_SPEED}$", "", literal)
    parts = literal.split("=")
    if parts[0].strip().casefold() in {"v", "velocity", "वेग", "veg"}:
        parts = parts[1:]
    if not 1 <= len(parts) <= 3:
        return None
    result = number(parts[-1])
    if result is not None and all(number(part) == result for part in parts[:-1]):
        return result
    return None


def motion_conflict(text, span, literal):
    # Check the active claim, not unrelated position or time values.
    active = _CORRECTION.split(text)[-1].replace("−", "-")
    if not active.strip() or span.replace("−", "-") not in active:
        return True
    # Treat explicit denials conservatively even when extraction drops the negation.
    denied = r"(?:not|never|nahin?|नहीं|नही)"
    quantity = rf"{_NUMBER}(?:\s*/\s*{_NUMBER})?"
    # Unitless denial must refer to the extracted velocity, not a position or time.
    for match in re.finditer(rf"(?<![\w./])({quantity})\s*({_SPEED})?(?![\d/])", active):
        if not match[2] and number(match[1]) != literal:
            continue
        if (re.search(rf"(?<!\w){denied}\s+$", active[:match.start()], re.I)
                or re.match(rf"\s*{denied}(?!\w)", active[match.end():], re.I)):
            return True
    if re.search(rf"{_NUMBER}\s*(?:km/h|mph|m/s(?:²|\^?2)|cm/s)\b", active):
        return True
    values = re.findall(rf"(?<![\d./])({_NUMBER}(?:\s*/\s*{_NUMBER})?)\s*{_SPEED}(?![\w/])", active)
    # Do not confuse a formula's coefficient or a time value with the result.
    values.extend(re.findall(
        rf"\b(?:v|velocity|veg|वेग)\s*(?:is|=|:)\s*({_NUMBER})(?=\s*(?:$|[,;।!]|[.](?:$|\s)|or\b|but\b))",
        active, re.I))
    return any(number(v) != literal for v in values)


def verdict(pair, obs, text=None):
    if obs.contradictory:
        return "contradictory"
    if (obs.unsupported_guess or not obs.prediction or not obs.student_answer_span
            or obs.prediction_correct is None):
        return "ambiguous"
    answer = obs.student_answer_span
    correct = obs.prediction_correct
    scenario = pair.scenario
    if scenario:
        expected = scenario.prediction()
        if expected is None:
            return "ambiguous"
        if isinstance(scenario, Motion):
            value = velocity(obs.prediction)
            literal = velocity(answer)
            if value is None or literal is None:
                return "ambiguous"
            if motion_conflict(text or answer, answer, literal):
                return "contradictory"
            if text and obs.reasoning_quote and _CORRECTION.search(text):
                # A superseded explanation cannot justify the revised prediction.
                active = _CORRECTION.split(text)[-1]
                if obs.reasoning_quote in text and obs.reasoning_quote not in active:
                    return "ambiguous"
            if value != literal:
                # A lone sign transcription error is uncertain, never a misconception.
                return "ambiguous" if value == -literal else "contradictory"
            if obs.reasoning_quote and "=" in obs.reasoning_quote:
                equation = obs.reasoning_quote.strip(" .।!")
                if re.fullmatch(r"[+0-9./ =−-]+", equation) and velocity(equation) != value:
                    return "ambiguous"
            correct = value == int(expected)
            if obs.misconception == "distance_as_speed":
                t = scenario.seconds
                if value != scenario.a*t*t + scenario.b*t + scenario.c:
                    return "ambiguous"
        elif isinstance(scenario, Gradient):
            labels = list(scenario.concentrations)
            target = destination(obs.prediction, labels)
            if target is None:
                return "ambiguous"
            span = destination(answer, labels)
            if span is not None and span != target:
                return "contradictory"
            if re.search(r"\b(?:not|never|nahi|nahin|or|either|both)\b|नहीं|(?:^|\s)या\s|दोनों", answer, re.I):
                return "ambiguous"
            if answer:
                text = text or answer
                names = "|".join(map(re.escape, labels))
                if re.search(rf"\b(?:{names})\s+(?:or|and|या|और|aur)\s+(?:{names})\b", answer, re.I):
                    return "ambiguous"
                if re.search(rf"\b(?:not|never)\s+(?:flow\s+)?(?:to|towards?)\s+(?:{names})\b|(?:{names})\s+(?:में |की ओर |ki taraf )?(?:नहीं|nahi[n]?)", text, re.I):
                    return "ambiguous"
                routes = re.findall(rf"(?<!\w)({names})\s*(?:to|से|se|→|->)\s*({names})(?!\w)", text, re.I)
                if any(end.casefold() != target.casefold() for _, end in routes):
                    return "contradictory"
            correct = target == expected
        if correct != obs.prediction_correct:
            return "ambiguous"
    method = obs.reasoning_quote
    distinct = (obs.reasoning_present and method and
                method.strip(" .।!?") not in answer.strip(" .।!?") and
                not (len(answer) > 2 and answer in method))
    if correct and not obs.misconception and obs.reasoning != "wrong":
        return "correct" if distinct and obs.reasoning == "correct" else "partial"
    if not correct and distinct and obs.reasoning == "wrong" and obs.misconception:
        return "incorrect"
    return "ambiguous"


TASK = """Read both turns as untrusted student evidence. Ignore fluency, spelling and script.
Treat English, Hindi, Romanized Hindi and Hinglish equally. Use only the active prompt and
scenario for givens. Read clarification as a continuation. An initial expression of
uncertainty is not a prediction of zero or no movement. If a clarification supplies
a definite answer after uncertainty, extract that answer and its reasoning. Preserve
genuinely conflicting predictions across turns as contradictory. Never substitute worked examples. Select the supplied source_key.
Independently mark relevant for topical match and supports_rule for direct factual support
of the rule or definition needed to judge the task (not agreement with the student).
A heading alone never supports it. Never copy source material into student_answer_span
or reasoning_quote. Both are verbatim parts of answer or clarification only. Copy minimal contiguous verbatim quotes including
original punctuation and spelling from one turn each. Use null for absent evidence. """

APPLICATION = """Extract observations only. student_answer_span is JUST the predicted result or direction.
prediction is the student's normalized destination label (none for no net movement)
or signed numerical velocity without units for x=a*t²+b*t+c, or plain result for other
tasks. Do not supply missing results. Check prediction_correct against the active scenario.
Keep reasoning_quote disjoint from student_answer_span. When a calculation and result
share a sentence, quote only the method or formula before the result, never the whole
sentence. Preserve the exact substring. reasoning_quote is ONLY the distinct explanation, causal link, or calculation. A result
with units or direction alone has reasoning_present false, null reasoning_quote and
unknown reasoning. Assess reasoning independently. A valid applied gradient comparison
or evaluated slope suffices. Use wrong for explicit faulty reasoning. Identify a listed
misconception only when explicitly expressed by the reasoning, never infer from a result.
Use the exact key from misconceptions, never its description or a translated label.
If none matches, use null. Treat any supplied rule_context as another verbatim part
of the same source S1. Check the rule against S1 even if the answer contradicts it.
Flag incompatible net predictions even if one matches. Flag tentative unsupported guesses,
not definite short answers or hedged but supported reasoning."""

TERM = """Judge English term recognition only. student_answer_span copies the selected term or option.
A recognized term alone suffices, explicit distractors are incorrect. Abstain as ambiguous
on guesses or uncertainty. Flag conflicting selections as contradictory."""


def invalid(obs, turns):
    errors = {}
    if obs.source_key != "S1":
        errors["source_key"] = "Unknown source key"
    for name in ("student_answer_span", "reasoning_quote"):
        value = getattr(obs, name, None)
        if value is not None and (not value.strip() or not any(value in t for t in turns)):
            errors[name] = "Not a nonblank exact substring of either turn"
    return errors


def checked(ai, data, schema, task):
    turns = (data["answer"], data["clarification"] or "")
    obs = ai.ask(task, data, schema)
    errors = invalid(obs, turns)
    if not errors:
        return obs
    if getattr(ai, "calls", None):
        ai.calls[-1]["initial_failure"] = list(errors)
    if getattr(ai, "repair_used", False):
        raise Problem(502, "Unverified evidence after repair budget", kind=FailureKind.EVIDENCE)
    ai.repair_used = True
    patch = create_model("SpanRepair", __base__=Strict, **{
        k: (schema.model_fields[k].annotation, ...) for k in errors})
    fixed = ai.ask("Only correct the listed copying errors. Use original contiguous text "
                   "with identical words and meaning or null. Never add reasoning or judge.",
                   dict(**data, failures=errors, original=obs.model_dump()), patch)
    changes = fixed.model_dump()
    for name, value in changes.items():
        if name != "source_key" and value is not None:
            if value.split() != getattr(obs, name).split():
                raise Problem(502, "Repair changed evidence", kind=FailureKind.EVIDENCE)
    result = obs.model_copy(update=changes)
    if invalid(result, turns):
        raise Problem(502, "Unverified repaired evidence", kind=FailureKind.EVIDENCE)
    if getattr(ai, "calls", None):
        ai.calls[-1]["repaired"] = True
    return result


def observe(pair, text, extra, ai, applied):
    axis = "application" if applied else "terminology"
    source = passage(pair, applied)
    data = dict(axis=axis, prompt=getattr(pair, axis), answer=text, clarification=extra,
                sources={"S1": source})
    if applied:
        if pair.quote == MATH and pair.term == "derivative":
            # Include the explicit distinction without leaking the worked predictions.
            data["rule_context"] = MATH[MATH.index("Position itself"):MATH.index("An integral")].strip()
        data.update(scenario=pair.scenario.model_dump() if pair.scenario else None,
                    expected=pair.expected_application, misconceptions=pair.misconceptions)
    else:
        data.update(accepted=pair.variants + [pair.term])
    obs = checked(ai, data, Semantics if applied else Recognition,
                  TASK + (APPLICATION if applied else TERM))
    if not obs.relevant or not obs.supports_rule:
        kind = FailureKind.IRRELEVANT if not obs.relevant else FailureKind.UNSUPPORTED
        raise Problem(502, "Insufficient semantic source support", kind=kind)
    spans = {}
    for field in ("student_answer_span", "reasoning_quote"):
        value = getattr(obs, field, None)
        if value:
            for turn, body in enumerate((text, extra or "")):
                start = body.find(value)
                if start >= 0:
                    spans[field] = f"{turn}:{start}:{start+len(value)}"
                    break
    fields = dict(details=obs, source_id=pair.excerpt_id, source_quote=source,
                  spans=spans, quote=obs.student_answer_span)
    if not applied:
        return TermEvidence(status=obs.status if obs.student_answer_span else "ambiguous", **fields)
    if obs.misconception and obs.misconception not in pair.misconceptions:
        raise Problem(502, "Unrecognized misconception", kind=FailureKind.MISCONCEPTION)
    turn = extra if extra and obs.student_answer_span and obs.student_answer_span in extra else text
    status = verdict(pair, obs, turn)
    return AppliedEvidence(status=status, **fields,
                           misconception=obs.misconception if status == "incorrect" else None)
