import json
from pathlib import Path

def cases(confirm=False):
    return [json.loads(line) for line in Path(__file__).with_name("confirmation.jsonl" if confirm else "blind.jsonl").read_text(
        encoding="utf-8-sig").splitlines()]

QUESTIONS = {
    "osmosis": "At equal pressure and temperature P (left) has 9% sugar and Q (right) has 3%. Only water crosses. Predict initial net water direction and explain.",
    "derivative": "Position x=-2t² metres, time in seconds. Find the signed instantaneous velocity at t=4 and explain."
}

CONFIRMATION = {
    "osmosis": "At equal temperature and pressure M on the left contains 8% sugar and N on the right 6%. The membrane passes only water. Which way is initial net water movement and why?",
    "derivative": "Position x=3t² metres, t in seconds. Find the signed instantaneous velocity at t=5 seconds and explain."
}
