"""Offline consistency and provenance audit of a synthetic live benchmark."""
import hashlib
import json
import argparse
from collections import Counter
from pathlib import Path
from statistics import mean, median
from math import ceil

from app.questions import predefined
from app.engine import classify
from app.models import ConceptScore, TermScore
from .benchmark import summarize
from .run import rows
from .independent import samples as fresh_rows


def audit(report, samples, blind=False, confirm=False):
    from .blind import QUESTIONS, CONFIRMATION
    blind = blind or confirm
    from .benchmark import blind_pair
    fingerprint_data = [samples, CONFIRMATION if confirm else QUESTIONS] if blind else samples
    records = report["records"]
    if report.get("dataset_hash") != hashlib.sha256(json.dumps(fingerprint_data).encode()).hexdigest():
        raise ValueError("Different dataset")
    if [r["index"] for r in records] != list(range(len(records))):
        raise ValueError("Incomplete or duplicated order")
    summary = summarize(records)
    interrupted = report.get("interrupted", [])
    claims = Counter()
    support = Counter()
    mismatches = []
    for r, row in zip(records, samples):
        if (r["expected"], r["expected_c"], r["expected_t"]) != (row["label"], row["c"], row["t"]):
            raise ValueError("Expected score mismatch")
        if "error" in r:
            mismatches.append([r["index"], r["error"]])
            continue
        pair = blind_pair(row["concept"], confirm) if blind else predefined(row["concept"])
        expected = classify(ConceptScore(score=r["c"]), TermScore(score=r["t"]))[0]
        if r["label"] != expected:
            raise ValueError("Classifier discrepancy")
        if (r["c"], r["t"]) != (row["c"], row["t"]):
            mismatches.append([r["index"], row["language"], row["c"], row["t"], r["c"], r["t"]])
        for key, claim in zip(("answer", "term"), r["claims"], strict=True):
            if claim["quote"] and claim["quote"] not in row[key]:
                raise ValueError("Unsupported learner quote")
            if claim.get("reasoning_quote") and claim["reasoning_quote"] not in row[key]:
                raise ValueError("Unsupported reasoning quote")
            if blind:
                details = claim["details"]
                if not (details["relevant"] and details["supports_rule"]
                        and details["source_key"] == "S1"):
                    raise ValueError("Missing support")
                answer_field = "student_answer_span" if "student_answer_span" in details else "quote"
                if details[answer_field] != claim["quote"]:
                    raise ValueError("Inconsistent quote")
                for field in (answer_field, "reasoning_quote"):
                    if details.get(field):
                        turn, start, end = map(int, claim["spans"][field].split(":"))
                        if turn or start < 0 or end > len(row[key]) or row[key][start:end] != details[field]:
                            raise ValueError("Invalid response coordinates")
            if claim["source_id"] != pair.excerpt_id:
                raise ValueError("Source ID mismatch")
            if "source_quote" not in claim:
                claims["local_abstention"] += 1
                continue
            if claim["source_quote"] not in pair.quote:
                raise ValueError("Unsupported citation")
            claims["verified"] += 1
            support[(row["concept"], key, claim["status"], claim["source_quote"])] += 1
    calls = [c for r in records + interrupted for c in r["calls"]]
    known = [c for c in calls if c["tokens"] is not None]
    ms = sorted(c["latency_ms"] for c in known)
    inputs = sum(c["input_tokens"] or 0 for c in known)
    outputs = sum((c["output_tokens"] or 0)+(c["thinking_tokens"] or 0) for c in known)
    summary.update(requests_including_interruptions=len(calls), usage_records=len(known),
                   input_including_interruptions=inputs, output_including_interruptions=outputs,
                   standard_equivalent_usd=round((inputs*.25 + outputs*1.50)/1e6, 6),
                   evidence_counts=dict(claims), mismatches=mismatches,
                   call_mean_ms=mean(ms) if ms else None, call_median_ms=median(ms) if ms else None,
                   call_p95_ms=ms[ceil(len(ms)*.95)-1] if ms else None)
    if blind:
        completed = [r for r in records if "label" in r]
        summary.update(
            validation_failures=dict(Counter(field for c in calls
                                             for field in c.get("initial_failure", []))),
            initial_invalid=sum("initial_failure" in c for c in calls),
            repairs=sum(any("initial_failure" in c for c in r["calls"])
                        for r in records + interrupted),
            repaired=sum(bool(c.get("repaired")) for c in calls),
            incomplete_groups=[g for g in sorted({r["group"] for r in samples})
                               if sum(r["group"] == g for r in completed) != 4],
            missing_by_label=[sum(r["expected"] == label and "error" in r for r in records)
                              for label in summary["labels"]])
        summary.pop("standard_equivalent_usd")
    return summary, support


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--blind", action="store_true")
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--export", action="store_true",
                        help="Write an aggregate snapshot without prompts, answers or identifiers")
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    args.blind = args.blind or args.confirm
    fresh = args.fresh
    path = Path("evaluation/live-results-fresh.json" if fresh else "evaluation/live-results.json")
    if args.blind:
        path = Path("evaluation/live-results-confirm.json" if args.confirm else "evaluation/live-results-blind.json")
    data = json.loads(path.read_text(encoding="utf8"))
    samples = fresh_rows() if fresh else rows()
    if args.blind:
        from .blind import cases
        samples = cases(args.confirm)
    result, spans = audit(data, samples, args.blind, args.confirm)
    if args.export:
        if len(samples) != len(data["records"]) or data["records"][-1].get("status") in (429, 503):
            raise SystemExit("Wait for the run to finish before exporting")
        target = Path("evaluation/transfer-summary.json" if fresh else "evaluation/development-summary.json")
        if args.blind:
            target = Path("evaluation/confirmation-summary.json" if args.confirm else "evaluation/blind-summary.json")
        result.update(dataset_hash=data["dataset_hash"],
                      interruptions=[r["status"] for r in data.get("interrupted", [])],
                      rejected_indices=[r["index"] for r in data["records"] if "error" in r])
        target.write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
    print(json.dumps(result, indent=2))
    for key, count in spans.items():
        print(count, *key)
