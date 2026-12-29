"""Independent observation contracts and server-side evidence checks."""
import re
from typing import Literal

from pydantic import create_model

from .adapters import (
    _destination as destination, _motion_conflict as motion_conflict,
    _number as number, _velocity as velocity,
    adapter_for_scenario, canonicalize_misconception, get_adapter, misconception_in_pair,
)
from .materials import FailureKind, Problem
from .models import Application, Observation, Strict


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
    adapter = get_adapter(pair.term)
    if adapter:
        scoped = adapter.passage_excerpt(pair.quote, applied)
        if scoped is not None:
            return scoped
    body = pair.quote.strip()
    if len(body.split()) < 8 or not re.search(r"[.!?।]", body):
        raise Problem(502, "Source requires definition review", kind=FailureKind.EVIDENCE)
    return body


def verdict(pair, obs, text=None, report=None, *, continuation=False):
    adapter_reason = None

    def finish(status, reason):
        if report:
            report(status, reason, adapter_reason)
        return status

    if obs.contradictory:
        return finish("contradictory", "CONTRADICTORY")
    if obs.unsupported_guess:
        return finish("ambiguous", "UNSUPPORTED_GUESS")
    if not obs.prediction:
        return finish("ambiguous", "MISSING_PREDICTION")
    if not obs.student_answer_span:
        return finish("ambiguous", "MISSING_SPAN")
    if obs.prediction_correct is None:
        return finish("ambiguous", "UNKNOWN_CORRECTNESS")
    answer = obs.student_answer_span
    correct = obs.prediction_correct
    scenario = pair.scenario
    selected = get_adapter(pair.concept)
    if selected and not isinstance(scenario, selected.scenario_type):
        return finish("ambiguous", "SCENARIO_MISMATCH")
    if scenario:
        adapter = adapter_for_scenario(scenario)
        if adapter:
            check_result = adapter.verify_verdict(scenario, obs, text)
            adapter_reason = check_result.reason
            if continuation and check_result.requires_single_turn:
                adapter_reason = "EXTRACTION_DISAGREEMENT"
                return finish("ambiguous", "ADAPTER_OVERRIDE")
            if check_result.override is not None:
                return finish(check_result.override, "ADAPTER_OVERRIDE")
            correct = check_result.correct
        else:
            expected = scenario.prediction()
            if expected is None:
                return finish("ambiguous", "INVALID_SCENARIO")
        if correct != obs.prediction_correct:
            return finish("ambiguous", "MODEL_DISAGREEMENT")
    method = obs.reasoning_quote
    distinct = (obs.reasoning_present and method and
                method.strip(" .।!?") not in answer.strip(" .।!?") and
                not (len(answer) > 2 and answer in method))
    if correct and not obs.misconception and obs.reasoning != "wrong":
        if distinct and obs.reasoning == "correct":
            return finish("correct", "SUPPORTED")
        if not obs.reasoning_present or not method:
            return finish("partial", "MISSING_REASONING")
        return finish("partial", "INCOMPLETE_REASONING" if distinct else "OVERLAPPING_REASONING")
    if not correct and distinct and obs.reasoning == "wrong" and obs.misconception:
        return finish("incorrect", "SUPPORTED_ERROR")
    return finish("ambiguous", "MISCONCEPTION_CONFLICT" if obs.misconception else "REASONING_CONFLICT")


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

APPLICATION = """Extract observations only. student_answer_span is the minimal exact result
or direction from the learner, separate from the method. Include any sign and unit as written.
prediction normalizes that same result. Never supply missing results, signs or units from the
scenario or expected answer. Follow the active scenario only:
- Motion (a, b, c, seconds): signed numerical velocity without units in prediction.
  Copy just the parseable velocity literal with its original sign and unit in student_answer_span.
  Normalize the learner's actual prediction even when scientifically incorrect. If the
  learner reports position as velocity, keep that reported number. Never replace it with
  the calculated derivative, a given time or the expected result. A wrong answer alone
  is not a contradiction. Mark contradictory only for incompatible learner claims.
- Circuit (voltage_v, current_a, resistance_ohm): signed numerical result with its physical
  unit (V, A or Ω) in prediction. Preserve the learner's dimension, polarity and SI scale.
- Gradient (concentrations): destination label or "none" for no net movement.
- Reaction (reactant_a, reactant_b): reactant identity or "tie" for simultaneous exhaustion.
Check prediction_correct against the active scenario independently of reasoning quality.
Keep reasoning_quote disjoint from student_answer_span. When a calculation and result
share a sentence, quote only the method or formula before the result, never the whole
sentence. Preserve the exact substring. reasoning_quote is ONLY the distinct explanation, causal link, or calculation. A result
with units or direction alone has reasoning_present false, null reasoning_quote and
unknown reasoning. Assess reasoning independently. A valid applied gradient comparison
or evaluated slope suffices. Use wrong for explicit faulty reasoning. Identify a listed
misconception only when explicitly expressed by the reasoning, never infer from a result.
Use the exact key from misconceptions, never its description or a translated label.
If none matches, use null. If rule_context is supplied separately, use it only as
rule reference alongside S1; do not treat non-verbatim summaries as source quotes.
Check the rule against S1 even if the answer contradicts it.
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
    model_source = source
    data = dict(axis=axis, prompt=getattr(pair, axis), answer=text, clarification=extra,
                sources={"S1": model_source})
    if applied:
        adapter = get_adapter(pair.concept) or get_adapter(pair.term)
        ctx = adapter.rule_context(pair.quote) if adapter else None
        if ctx and ctx in pair.quote:
            # Verbatim excerpt from the same authoritative source S1 (without worked predictions).
            # Keep `source` unchanged for AppliedEvidence.source_quote provenance checks.
            if ctx not in model_source:
                model_source = f"{model_source}\n\n{ctx}"
                data["sources"] = {"S1": model_source}
        elif ctx:
            # Non-verbatim helper summary stays separate from S1.
            data["rule_context"] = ctx
        data.update(scenario=pair.scenario.model_dump() if pair.scenario else None,
                    expected=pair.expected_application, misconceptions=pair.misconceptions)
    else:
        data.update(accepted=pair.variants + [pair.term])
    obs = checked(ai, data, Semantics if applied else Recognition,
                  TASK + (APPLICATION if applied else TERM))
    return validated_observation(pair, text, extra, obs, applied, source, getattr(ai, "qa_verdict", None))


def validated_observation(pair, text, extra, obs, applied, source, report=None):
    if invalid(obs, (text, extra or "")):
        raise Problem(502, "Unverified evidence", kind=FailureKind.EVIDENCE)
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
    if applied:
        if obs.misconception and not misconception_in_pair(pair, obs.misconception):
            raise Problem(502, "Unrecognized misconception", kind=FailureKind.MISCONCEPTION)
        canonical_obs_error = canonicalize_misconception(pair.concept, obs.misconception)
        if canonical_obs_error != obs.misconception:
            obs = obs.model_copy(update={"misconception": canonical_obs_error})
    fields = dict(details=obs, source_id=pair.excerpt_id, source_quote=source,
                  spans=spans, quote=obs.student_answer_span)
    if not applied:
        return TermEvidence(status=obs.status if obs.student_answer_span else "ambiguous", **fields)
    turn = extra if extra and obs.student_answer_span and obs.student_answer_span in extra else text
    status = verdict(pair, obs, turn, report, continuation=extra is not None)
    return AppliedEvidence(
        status=status,
        **fields,
        misconception=canonical_obs_error if status == "incorrect" else None,
    )
