"""One pass only. Inputs are synthetic. No prompts or keys in the report."""
import json
import math
import argparse
import hashlib
import re
from pathlib import Path
from collections import Counter
from statistics import mean, median
from time import perf_counter, sleep

from google import genai
from google.genai import types

from app.models import Outcome
from app.live import Gemini
from app.materials import Problem
from app.questions import predefined
from app.workflow import Session, evaluate
from .verify import MODEL, credential
from .run import rows
from .independent import samples as fresh_rows, transfer


def summarize(records):
    complete = [r for r in records if "label" in r]
    calls = [c for r in records for c in r["calls"]]
    times = sorted(r["ms"] for r in complete)
    labels = list(Outcome)
    matrix = [[sum(r["expected"] == a and r["label"] == b for r in complete)
               for b in labels] for a in labels]
    groups = [[(r["c"], r["t"], r["label"]) for r in complete if r["group"] == group]
              for group in sorted({r["group"] for r in records})]
    full = [g for g in groups if len(g) == 4]
    return dict(model=MODEL, attempted=len(records), completed=len(complete),
                errors=dict(Counter(r["error"] for r in records if "error" in r)),
                matrix=matrix, labels=labels,
                label_matches=sum(r["label"] == r["expected"] for r in complete),
                concept_matches=sum(r["c"] == r["expected_c"] for r in complete),
                term_matches=sum(r["t"] == r["expected_t"] for r in complete),
                abstained=sum(r["label"] == Outcome.INCONCLUSIVE for r in complete),
                wrong_confident=sum(r["label"] != r["expected"] and
                                    r["label"] != Outcome.INCONCLUSIVE for r in complete),
                consistent=sum(len(set(g)) == 1 for g in full), groups=len(full),
                requests=len(calls), mean_ms=mean(times) if times else None,
                median_ms=median(times) if times else None,
                p95_ms=times[math.ceil(.95*len(times))-1] if times else None,
                **{k: sum(c[k] or 0 for c in calls) for k in
                   ("input_tokens", "output_tokens", "thinking_tokens", "tokens")})


class Paced(Gemini):
    def __init__(self, client, interval):
        super().__init__(client)
        self.interval = interval

    def ask(self, task, data, schema):
        if self.calls:
            sleep(self.interval)
        return super().ask(task, data, schema)


def blind_pair(key, confirm=False):
    from app.questions import Gradient, Motion
    from .blind import QUESTIONS, CONFIRMATION
    bio = key == "osmosis"
    scenario = (Gradient(concentrations={"P": 9, "Q": 3}, water_passes=True,
                         solute_passes=False, equal_pressure=True) if bio else
                Motion(a=-2, b=0, c=0, seconds=4))
    if confirm:
        scenario = (Gradient(concentrations={"M": 8, "N": 6}, water_passes=True,
                             solute_passes=False, equal_pressure=True) if bio else
                    Motion(a=3, b=0, c=0, seconds=5))
    return predefined(key).model_copy(update=dict(
        scenario=scenario, application=(CONFIRMATION if confirm else QUESTIONS)[key],
        expected_application="Toward higher impermeant sugar" if bio else
        "Apply the power rule to position and evaluate the signed slope"))


def run(client, resume=False, interval=0, fresh=False, blind=False, confirm=False):
    from .blind import cases, QUESTIONS, CONFIRMATION
    blind = blind or confirm
    records = []
    previous = []
    path = Path("evaluation/live-results-fresh.json" if fresh else "evaluation/live-results.json")
    samples = fresh_rows() if fresh else rows()
    if blind:
        samples = cases(confirm)
        path = Path("evaluation/live-results-confirm.json" if confirm else "evaluation/live-results-blind.json")
    if path.exists() and not resume:
        raise SystemExit("Preserve the existing report. Use --resume for interrupted runs.")
    fingerprint = hashlib.sha256(json.dumps([samples, CONFIRMATION if confirm else QUESTIONS] if blind else samples).encode()).hexdigest()
    if resume:
        saved = json.loads(path.read_text(encoding="utf8"))
        if saved["summary"]["model"] != MODEL or saved.get("dataset_hash") != fingerprint:
            raise SystemExit("Cannot resume changed evaluation")
        records = saved["records"]
        previous = saved.get("interrupted", [])
        if records and records[-1].get("status") in (429, 503):
            previous.append(records.pop())
    for i, row in enumerate(samples):
        if i < len(records):
            continue
        if records:
            sleep(interval)
        ai = Paced(client, interval)
        ai.model = MODEL
        pair = transfer(row["concept"]) if fresh else predefined(row["concept"])
        if blind:
            pair = blind_pair(row['concept'], confirm)
        session = Session(pair, True, application=row["answer"],
                          terminology=row["term"])
        result = dict(index=i, group=row["group"], expected=row["label"],
                      expected_c=row["c"], expected_t=row["t"], calls=ai.calls)
        start = perf_counter()
        stop = False
        try:
            evaluate(session, ai)
            f = session.finding
            result.update(label=f.outcome, c=f.concept.score, t=f.terminology.score,
                          claims=[getattr(session.evidence, axis).model_dump()
                                  for axis in ("application", "terminology")])
        except Problem as exc:
            result.update(error=exc.detail, status=exc.status)
            if exc.status == 429:
                message = str(getattr(exc.__context__, "message", ""))
                quota = re.findall(r"(?i)limit: [0-9]+|retry in [0-9.]+s|requests_per_[a-z_]+|perminute|perday", message)
                print("Quota information", quota, flush=True)
                result["quota"] = quota
            stop = exc.status in (429, 503)
        result["ms"] = round((perf_counter()-start-interval*max(0, len(ai.calls)-1))*1000)
        records.append(result)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(dict(summary=summarize(records), records=records,
                        dataset_hash=fingerprint, interrupted=previous), ensure_ascii=False), encoding="utf8")
        temp.replace(path)
        print(i, result.get("label", result.get("error")), flush=True)
        if stop:
            break
    print(json.dumps(summarize(records)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--interval", type=float, default=4.2)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--blind", action="store_true")
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    config = types.HttpOptions(timeout=30000, retry_options=types.HttpRetryOptions(attempts=1))
    with genai.Client(api_key=credential(), http_options=config) as client:
        run(client, args.resume, args.interval, args.fresh, args.blind, args.confirm)
