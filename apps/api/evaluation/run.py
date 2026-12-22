import argparse
import json
import os
from collections import defaultdict
from pathlib import Path
from statistics import mean
from time import perf_counter

from app.live import Gemini
from app.materials import Problem
from app.questions import predefined, check
from app.content import DEMOS
from app.workflow import Session, evaluate


def rows():
    return [json.loads(line) for line in Path(__file__).with_name(
        "heldout.jsonl").read_text(encoding="utf8").splitlines()]


def measure(live=False):
    if live and not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        raise SystemExit("Live evaluation blocked: missing credentials")
    stats = dict(completed=0, label_matches=0, concept_matches=0, term_matches=0,
                 incorrect_confident=0, abstained=0, invalid_outputs=0,
                 validated_references=0, failures=0)
    groups = defaultdict(list)
    samples, elapsed, tokens = rows(), [], []
    for row in samples:
        key = row["concept"]
        pair = predefined(key)
        check(pair, DEMOS[key].pages[0], key)
        session = Session(pair, live, application=row["answer"], terminology=row["term"])
        ai = Gemini() if live else None
        start = perf_counter()
        try:
            evaluate(session, ai)
        except Problem as exc:
            stats["failures"] += 1
            stats["invalid_outputs"] += exc.status == 502
            if exc.status == 503:
                break
            continue
        elapsed.append((perf_counter()-start)*1000)
        if ai:
            tokens.extend(call["tokens"] for call in ai.calls if call["tokens"] is not None)
        f = session.finding
        c, t = f.concept.score, f.terminology.score
        groups[row["group"]].append((c, t, f.outcome))
        stats["completed"] += 1
        stats["label_matches"] += f.outcome == row["label"]
        stats["concept_matches"] += c == row["c"]
        stats["term_matches"] += t == row["t"]
        stats["incorrect_confident"] += f.outcome != row["label"] and f.outcome != "INCONCLUSIVE"
        stats["abstained"] += f.outcome == "INCONCLUSIVE"
        stats["validated_references"] += f.source_id == DEMOS[key].pages[0].excerpt_id
    complete = [v for v in groups.values() if len(v) == 4]
    return dict(mode="live" if live else "mock", dataset=len(samples), **stats,
                consistent_groups=sum(len(set(v)) == 1 for v in complete),
                complete_groups=len(complete), mean_local_ms=round(mean(elapsed), 4) if elapsed else None,
                reported_tokens=sum(tokens) if tokens else None,
                abstention_rate=stats["abstained"]/len(elapsed) if elapsed else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    print(json.dumps(measure(parser.parse_args().live), indent=2))
