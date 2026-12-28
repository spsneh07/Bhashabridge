"""One authorized, sequential QA journey per process. No credentials or prompts on disk."""
import json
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
    "C1": Case("en-voltage", "ohms_law", "en", 8, 10),
    "C2": Case("hi-current", "ohms_law", "hi", 11, 13),
    "C3": Case("hinglish-resistance", "ohms_law", "hinglish", 11, 13),
    "C4": Case("en-first", "limiting_reactant", "en", 8, 10),
    "C5": Case("hi-second", "limiting_reactant", "hi", 11, 13),
    "C6": Case("hinglish-tie", "limiting_reactant", "hinglish", 11, 13),
}


def plan():
    return {key: dict(asdict(case), seconds=240 if key == "A1" else 480,
                      max_count_requests=case.cap, max_input=INPUT, max_output=OUTPUT,
                      reserve_nusd=case.cap * case.reservation)
            for key, case in CASES.items()}


class StopRun(Exception):
    pass


class Run:
    def __init__(self, root, key):
        self.lock = Lock()
        self.key, self.case = key, CASES[key]
        self.id = uuid4().hex
        self.folder = root / self.id
        self.folder.mkdir(parents=True, exist_ok=False)
        self.log = self.folder / "events.jsonl"
        self.log.touch(exist_ok=False)
        self.deadline = monotonic() + plan()[key]["seconds"]
        self.remaining = self.case.cap * self.case.reservation
        self.events = []
        self.count = self.streak = 0
        self.closed = False

    def require(self, condition):
        if not condition or self.closed or monotonic() >= self.deadline:
            self.closed = True
            raise StopRun("QA gate closed")

    def reserve(self, model, operation, axis):
        with self.lock:
            self.require(model == self.case.model and self.count < self.case.cap
                         and self.remaining >= self.case.reservation
                         and self.count == len(self.events))
            self.count += 1
            self.remaining -= self.case.reservation
            return dict(run_id=self.id, attempt=self.count, model=model, operation=operation,
                        axis=axis, reserved_nusd=self.case.reservation)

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

    def accept(self, run_id, count, scores):
        with self.lock:
            self.require(run_id == self.id and self.case.expected <= count == self.count
                         and count == len(self.events) and count <= self.case.cap)
            self.require(self.log.read_text(encoding="utf-8").splitlines()
                         == [json.dumps(e) for e in self.events])
            good = []
            for n, e in enumerate(self.events, 1):
                self.require(e["run_id"] == self.id and e["attempt"] == n
                             and e["model"] == self.case.model and e["count_status"] == 200)
                if e["upstream_status"] == 200:
                    self.require(e["version"] == self.case.model and 0 < e["input"] <= e["counted"] <= INPUT
                                 and 0 < e["output"] <= OUTPUT)
                    good.append((e["operation"], e["axis"]))
                else:
                    self.require(e["upstream_status"] in TRANSIENT or e["upstream_status"] is None)
            baseline = ({"A1": (2, 0), "C1": (2, 0), "C4": (2, 0),
                         "C2": (0, 2), "C5": (0, 2)}.get(self.key, (0, 0)))
            outcome = {(2, 0): "LIKELY_LANGUAGE_GAP", (0, 2): "POSSIBLE_CONCEPT_GAP",
                       (0, 0): "POSSIBLE_MIXED_GAP"}[baseline]
            expected = [(*baseline, outcome)]
            phases = ["bridgecheck"]
            if self.key != "A1":
                phases.append("bridgeback")
                expected.append((2, 2, "UNDERSTANDING_DEMONSTRATED"))
            self.require(scores == expected and len(good) >= self.case.expected)
            axes = [(op, axis) for op, axis in good if axis != "none"]
            self.require([pair for i, pair in enumerate(axes) if i == 0 or pair != axes[i-1]] ==
                         [(op, axis) for op in phases for axis in ("application", "terminology")])
            generation = 2 if self.case.language == "en" else 3
            if self.key in ("A1", "B1"):
                stages = [(e["operation"], e["axis"], e.get("schema")) for e in self.events
                          if e["upstream_status"] == 200]
                expected_stages = []
                for phase in phases:
                    if phase == "bridgeback":
                        expected_stages.append(("lesson", "none", "Plan"))
                    operation = "questions" if phase == "bridgecheck" else "other"
                    expected_stages.extend((operation, "none", schema)
                                           for schema in ("Review", "Translation", "Review"))
                    expected_stages.extend([(phase, "application", "Semantics"),
                                            (phase, "terminology", "Recognition")])
                # A span repair must immediately follow the corresponding diagnosis.
                for i, (op, axis, schema) in enumerate(stages):
                    if schema == "SpanRepair":
                        self.require(i > 0 and stages[i-1][:2] == (op, axis)
                                     and stages[i-1][2] in ("Semantics", "Recognition"))
                self.require([stage for stage in stages if stage[2] != "SpanRepair"] == expected_stages)
            self.require(good[:generation] == [("questions", "none")] * generation
                         and good[-1] == axes[-1])
            if self.key != "A1":
                self.require(good.count(("other", "none")) >= generation)
                if baseline[0] == 0:
                    self.require(("lesson", "none") in good)
            self.closed = True
            result = dict(run_id=self.id, case=self.key, model=self.case.model, count=count,
                          scores=scores, source="live", status="PASS")
            with (self.folder / "acceptance.json").open("x", encoding="utf-8") as out:
                json.dump(result, out)
            return result
