"""QA-only instrumented uvicorn launcher enforcing a HARD global HTTP-attempt cap.

Wraps ``app.live.Gemini._request`` across the entire server process so EVERY
browser-triggered provider request (generation, Review, translation, eval,
span repair, lesson plan, BridgeBack, and internal transient retries) is
counted and strictly capped. Zero production code modified.
"""
from __future__ import annotations

import json
import os
import sys
import threading
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

import app.live as live  # noqa: E402
from fastapi import Request  # noqa: E402
from app.main import app  # noqa: E402
from app.materials import FailureKind, Problem  # noqa: E402

CAP = int(os.environ.get("STAGE2C_HTTP_CAP", "20"))
LOG_PATH = Path(os.environ.get("STAGE2C_HTTP_LOG", str(ROOT / ".runtime" / "qa" / "stage2c-http-log.jsonl")))
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
if LOG_PATH.exists():
    LOG_PATH.unlink()

_lock = threading.Lock()
_count = 0
_events: list[dict] = []
_orig_request = live.Gemini._request


async def _capped_request(self, **kwargs):
    global _count
    with _lock:
        if _count >= CAP:
            raise Problem(
                429,
                f"Stage 2C hard HTTP cap reached ({CAP})",
                code="qa_cap_exceeded",
                kind=FailureKind.RATE,
            )
        _count += 1
        num = _count
    started = perf_counter()
    try:
        return await _orig_request(self, **kwargs)
    finally:
        elapsed_ms = round((perf_counter() - started) * 1000)
        entry = {
            "attempt": num,
            "cap": CAP,
            "operation": self.trace.operation,
            "axis": self.axis,
            "model": self.model,
            "duration_ms": elapsed_ms,
            "upstream_status": getattr(self, "upstream_status", None),
        }
        with _lock:
            _events.append(entry)
            with LOG_PATH.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry) + "\n")


live.Gemini._request = _capped_request


@app.get("/_qa/http-count")
def qa_http_count():
    with _lock:
        return {"count": _count, "cap": CAP, "events": list(_events)}


@app.get("/_qa/latest-scenario")
def qa_latest_scenario(request: Request):
    """QA-only loopback endpoint for active typed scenario (no secrets/learner text)."""
    env = os.getenv("BRIDGE_ENV", "development").strip().lower()
    if env not in ("development", "test"):
        raise Problem(404, "Not found")
    client_host = request.client.host if request.client else ""
    if client_host not in ("127.0.0.1", "::1"):
        raise Problem(403, "Loopback only")
    import app.routes as routes
    from app.workflow import Memory
    if not isinstance(routes.store, Memory):
        return {"available": False}
    with routes.store.lock:
        sessions = [v for (k, _), (_, v) in routes.store.records.items() if k == "session"]
    if not sessions:
        return {"available": False}
    latest = sessions[-1]
    active = latest.transfer or latest
    return {
        "available": True,
        "concept": active.pair.concept,
        "scenario": active.pair.scenario.model_dump() if active.pair.scenario else None,
        "is_transfer": latest.transfer is not None,
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("STAGE2C_API_PORT", "18001"))
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
