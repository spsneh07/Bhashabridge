"""Opt-in Gemini lesson checks on fixed mock diagnoses, never learner sessions."""
import json
from time import sleep
from google import genai
from google.genai import types

from app.live import Gemini
from app.materials import Problem
from app.questions import predefined
from app.teaching import lesson
from app.workflow import Session, evaluate
from .verify import MODEL, credential


def run(client):
    rows = []
    for key, answer, term in [
        ("osmosis", "B to A because water goes to less sugar.", "osmosis"),
        ("derivative", "t² hai toh speed 9 m/s", "derivative")
    ]:
        s = Session(predefined(key), False, application=answer, terminology=term)
        evaluate(s, None)
        for mode, lang in zip(("story", "visual", "steps"), ("en", "hi", "hinglish")):
            if rows:
                sleep(4.2)
            ai = Gemini(client)
            ai.model = MODEL
            s.language = lang
            row = dict(concept=key, mode=mode, language=lang, calls=ai.calls)
            try:
                result = lesson(s, mode, ai)
                row["grounded"] = all(result["sources"][ref] in s.pair.quote
                                      for b in result["blocks"] for ref in b["refs"])
                row["blocks"] = len(result["blocks"])
            except Problem as problem:
                row.update(error=problem.detail, status=problem.status)
            rows.append(row)
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    options = types.HttpOptions(timeout=30000, retry_options=types.HttpRetryOptions(attempts=1))
    with genai.Client(api_key=credential(), http_options=options) as client:
        run(client)
