"""One authorized, sequential QA journey per process. No credentials or prompts on disk."""
import json
import re
from dataclasses import asdict, dataclass
from threading import Lock
from time import monotonic
from uuid import uuid4

INPUT, OUTPUT = 8192, 2048
PRIMARY = "gemini-3.1-flash-lite"
CANDIDATE = "gemini-3.5-flash-lite"
# Nanodollars per token, including thoughts in the output allowance.
RATES = {PRIMARY: (250, 1500), CANDIDATE: (300, 2500)}
TRANSIENT = {408, 500, 502, 503, 504}
RESERVATION_FIELDS = frozenset({
    "run_id", "attempt", "model", "operation", "axis",
    "reserved_nusd", "call_id", "schema",
})


def strict_equal(left, right):
    """Recursive type-strict equality (rejects bool/int/float substitutions)."""
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(strict_equal(left[k], right[k]) for k in left)
    if isinstance(left, (list, tuple)):
        return len(left) == len(right) and all(strict_equal(a, b) for a, b in zip(left, right))
    return left == right


@dataclass(frozen=True)
class Case:
    mode: str
    concept: str
    language: str
    expected: int
    cap: int
    model: str = PRIMARY

    @property
    def reservation(self):
        prompt, completion = RATES[self.model]
        return INPUT * prompt + OUTPUT * completion


CASES = {
    "A1": Case("bio-hi", "osmosis", "hi", 5, 8),
    "B1": Case("math-hinglish", "derivative", "hinglish", 11, 16, CANDIDATE),
    "C1": Case("en-voltage", "ohms_law", "en", 6, 10),
    "C2": Case("hi-current", "ohms_law", "hi", 11, 13),
    "C3": Case("hinglish-resistance", "ohms_law", "hinglish", 11, 13),
    "C4": Case("en-first", "limiting_reactant", "en", 6, 10),
    "C5": Case("hi-second", "limiting_reactant", "hi", 11, 13),
    "C6": Case("hinglish-tie", "limiting_reactant", "hinglish", 11, 13),
}


CUSTOM = Case("synthetic-osmosis", "osmosis", "en", 4, 6)


def plan(custom_material=False):
    cases = {"CUSTOM": CUSTOM} if custom_material else CASES
    return {key: dict(asdict(case), seconds=240 if key in ("A1", "CUSTOM") else 480,
                      max_count_requests=case.cap, max_input=INPUT, max_output=OUTPUT,
                      reserve_nusd=case.cap * case.reservation)
            for key, case in cases.items()}


class StopRun(Exception):
    pass


class Run:
    def __init__(self, root, key, *, custom_material=False):
        if key not in plan(custom_material):
            raise StopRun("case_not_authorized")
        self.lock = Lock()
        self.key, self.case = key, CUSTOM if custom_material else CASES[key]
        self.id = uuid4().hex
        self.folder = root / self.id
        self.folder.mkdir(parents=True, exist_ok=False)
        self.log = self.folder / "events.jsonl"
        self.log.touch(exist_ok=False)
        self.deadline = monotonic() + plan(custom_material)[key]["seconds"]
        self.remaining = self.case.cap * self.case.reservation
        self.events = []
        self.reservations = []
        self.count = self.streak = 0
        self.closed = False

    def require(self, condition, reason="gate_closed"):
        if not condition or self.closed or monotonic() >= self.deadline:
            self.closed = True
            raise StopRun(reason)

    def reserve(self, model, operation, axis, call_id=None, schema=None):
        with self.lock:
            self.require(model == self.case.model and self.count < self.case.cap
                         and self.remaining >= self.case.reservation
                         and self.count == len(self.events))
            self.count += 1
            self.remaining -= self.case.reservation
            record = dict(run_id=self.id, attempt=self.count, model=model, operation=operation,
                          axis=axis, reserved_nusd=self.case.reservation, call_id=call_id, schema=schema)
            self.reservations.append(record)
            return record.copy()

    def finish(self, event, transient=False):
        with self.lock:
            self.streak = self.streak + 1 if transient else 0
            self.closed |= self.streak >= 2 or monotonic() >= self.deadline
            with self.log.open("a", encoding="utf-8") as out:
                out.write(json.dumps(event) + "\n")
            self.events.append(event.copy())

    def snapshot(self):
        with self.lock:
            return dict(source="live", run_id=self.id, case=self.key, mode=self.case.mode,
                        model=self.case.model, count=self.count, cap=self.case.cap,
                        remaining_ms=max(0, int((self.deadline - monotonic()) * 1000)),
                        closed=self.closed or monotonic() >= self.deadline, events=self.events.copy())

    def reconcile(self, calls):
        self.require(len(self.reservations) == self.count == len(self.events)
                     and self.remaining == (self.case.cap - self.count) * self.case.reservation)
        for idx, (record, event) in enumerate(zip(self.reservations, self.events), start=1):
            self.require(isinstance(record, dict) and isinstance(event, dict)
                         and set(record) == RESERVATION_FIELDS
                         and record["run_id"] == self.id
                         and type(record["attempt"]) is int and record["attempt"] == idx
                         and record["model"] == self.case.model
                         and type(record["operation"]) is str and bool(record["operation"])
                         and type(record["axis"]) is str and bool(record["axis"])
                         and type(record["reserved_nusd"]) is int and record["reserved_nusd"] == self.case.reservation
                         and type(record["call_id"]) is str and bool(record["call_id"])
                         and (record["schema"] is None or (type(record["schema"]) is str and bool(record["schema"])))
                         and all(k in event and strict_equal(event[k], v) for k, v in record.items()))
        seen = set()
        n = 0
        for call in calls:
            identity = call.get("call_id")
            # Two consecutive transport failures already close the run in finish().
            retries = call.get("retries")
            self.require(isinstance(identity, str) and identity and identity not in seen
                         and call.get("provider") == "google-genai" and call.get("model") == self.case.model
                         and type(retries) is int and 0 <= retries <= 1 and n + retries < self.count)
            seen.add(identity)
            counted = self.events[n].get("counted")
            for retry in range(retries + 1):
                e = self.events[n]
                n += 1
                self.require(e.get("run_id") == self.id and type(e.get("attempt")) is int and e.get("attempt") == n
                             and type(e.get("count_status")) is int and e.get("count_status") == 200
                             and type(e.get("counted")) is int and 0 < e["counted"] == counted <= INPUT
                             and "upstream_status" in e
                             and all(call.get(k) and strict_equal(call[k], e.get(k))
                                     for k in ("call_id", "model", "operation", "axis", "schema")))
                if retry < retries:
                    # A failed transport has a preflight count but no provider usage.
                    self.require(e["upstream_status"] in (None, 500, 502, 503, 504)
                                 and all(e.get(k) is None for k in
                                         ("version", "input", "output", "output_tokens", "thinking_tokens")))
                    continue
                self.require(e["upstream_status"] == 200 and e.get("version") == self.case.model
                             and type(e.get("input")) is int and 0 < e["input"] <= e["counted"]
                             and type(e.get("output")) is int and 0 < e["output"] <= OUTPUT
                             and type(call.get("input_tokens")) is int and type(call.get("tokens")) is int
                             and call["input_tokens"] == e["input"]
                             and call.get("tokens") == e["input"] + e["output"])
                for k in ("output_tokens", "thinking_tokens"):
                    value = e.get(k)
                    self.require(type(value) is type(call.get(k)) and value == call.get(k) and
                                 (value is None or type(value) is int and 0 <= value <= e["output"]))
                self.require((e.get("output_tokens") or 0) + (e.get("thinking_tokens") or 0) <= e["output"])
        self.require(n == self.count)

    def reconcile_lifecycle(self, calls):
        traces = {}
        next_attempt = {}
        retries = {}
        repaired = set()
        pending = None
        for call in calls:
            op, axis, schema = call["operation"], call["axis"], call["schema"]
            if self.key in ("A1", "B1", "CUSTOM") or op in ("bridgecheck", "bridgeback"):
                # Each supported stage uses one Gemini instance for the entire request trace.
                trace, _, ordinal = call["call_id"].partition(":")
                retries[op] = retries.get(op, 0) + call["retries"]
                self.require(retries[op] <= 2 and re.fullmatch("[0-9a-f]{24}", trace)
                             and (op in traces or trace not in traces.values())
                             and traces.setdefault(op, trace) == trace
                             and ordinal == str(next_attempt.get(op, 1)))
                next_attempt[op] = int(ordinal) + 1 + call["retries"]
            if pending is not None:
                self.require((op, axis) == pending and schema == "SpanRepair"
                             and call.get("repaired") is True and "initial_failure" not in call)
                repaired.add(op)
                pending = None
                continue
            self.require(schema != "SpanRepair" and "repaired" not in call)
            if "initial_failure" in call:
                failures = call["initial_failure"]
                allowed = ("source_key", "student_answer_span")
                if schema == "Semantics":
                    allowed += ("reasoning_quote",)
                self.require(op in ("bridgecheck", "bridgeback") and op not in repaired
                             and (axis, schema) in (("application", "Semantics"), ("terminology", "Recognition"))
                             and isinstance(failures, list) and failures
                             and all(field in allowed for field in failures)
                             and len(set(failures)) == len(failures))
                pending = (op, axis)
        self.require(pending is None)

    def accept(self, run_id, count, scores, calls, *, document=None):
        with self.lock:
            self.require(run_id == self.id and self.case.expected <= count == self.count
                         and count == len(self.events) and count <= self.case.cap)
            self.require(self.log.read_text(encoding="utf-8").splitlines()
                         == [json.dumps(e) for e in self.events])
            self.reconcile(calls)
            self.reconcile_lifecycle(calls)
            good = [(c["operation"], c["axis"]) for c in calls]
            custom = self.key == "CUSTOM"
            self.require(custom == (document is not None))
            baseline = ({"CUSTOM": (2, 0), "A1": (2, 0), "C1": (2, 0), "C4": (2, 0),
                         "C2": (0, 2), "C5": (0, 2)}.get(self.key, (0, 0)))
            outcome = {(2, 0): "LIKELY_LANGUAGE_GAP", (0, 2): "POSSIBLE_CONCEPT_GAP",
                       (0, 0): "POSSIBLE_MIXED_GAP"}[baseline]
            expected = [(*baseline, outcome)]
            phases = ["bridgecheck"]
            if self.key != "A1" and not custom:
                phases.append("bridgeback")
                expected.append((2, 2, "UNDERSTANDING_DEMONSTRATED"))
            self.require(scores == expected and len(good) >= self.case.expected)
            axes = [(op, axis) for op, axis in good if axis != "none"]
            self.require([pair for i, pair in enumerate(axes) if i == 0 or pair != axes[i-1]] ==
                         [(op, axis) for op in phases for axis in ("application", "terminology")])
            gen_schemas = ("Review",) if self.case.language == "en" else ("Review", "Translation", "Review")
            if custom:
                gen_schemas = ("SelectedPair", "Review")
            generation = len(gen_schemas)
            stages = [(e["operation"], e["axis"], e.get("schema")) for e in calls]
            expected_stages = []
            for phase in phases:
                if phase == "bridgeback" and baseline[0] == 0:
                    expected_stages.append(("lesson", "none", "Plan"))
                operation = "questions" if phase == "bridgecheck" else "other"
                expected_stages.extend((operation, "none", schema) for schema in gen_schemas)
                expected_stages.extend([(phase, "application", "Semantics"),
                                        (phase, "terminology", "Recognition")])
            self.require([stage for stage in stages if stage[2] != "SpanRepair"] == expected_stages)
            self.require(good[:generation] == [("questions", "none")] * generation
                         and good[-1] == axes[-1])
            if "bridgeback" in phases:
                self.require(good.count(("other", "none")) >= generation)
                if baseline[0] == 0:
                    self.require(("lesson", "none") in good)
            self.closed = True
            result = dict(run_id=self.id, case=self.key, model=self.case.model, count=count,
                          scores=scores, source="live", status="PASS")
            if custom:
                result.update(construction="SelectedPair", origin=document.origin,
                              document_id=document.id, excerpt_id=document.pages[0].excerpt_id,
                              pages=len(document.pages), synthetic=True, intervention="term_only",
                              transfer="unsupported", reserved_nusd=count * self.case.reservation)
            with (self.folder / "acceptance.json").open("x", encoding="utf-8") as out:
                json.dump(result, out)
            return result
