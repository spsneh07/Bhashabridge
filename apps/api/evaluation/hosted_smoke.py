"""Opt-in migration-independent hosted test. Only synthetic resources and local HTTP."""
import os
import secrets
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import httpx

from app.materials import Problem
from app.storage import Postgres, configured_store, digest


@contextmanager
def server():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    token = secrets.token_urlsafe()
    child = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
         "--port", str(port), "--no-access-log"],
        env={**os.environ, "BRIDGE_GATEWAY_TOKEN": token},
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{port}/v2/", timeout=25,
                          trust_env=False, headers={"x-bridge-gateway": token}) as client:
            for _ in range(100):
                if child.poll() is not None:
                    raise RuntimeError("Check private API startup and storage configuration")
                try:
                    if client.get("../health").is_success:
                        break
                except httpx.ConnectError:
                    pass
                time.sleep(.2)
            else:
                raise RuntimeError("API startup timeout")
            yield client
    finally:
        if child.poll() is None:
            child.terminate()
        child.wait(timeout=10)


def run():
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    store = configured_store()
    assert isinstance(store, Postgres)
    store.start()
    keys = {}
    answer = "पानी A से B जाएगा क्योंकि B में चीनी अधिक है।"

    def call(path, body=None, *, method="POST", kind="session", status=200):
        headers = {f"x-{kind}-key": keys[kind]} if kind in keys else {}
        response = client.request(method, path, json=body, headers=headers)
        assert response.status_code == status, (path, response.status_code)
        return response.json()

    try:
        with server() as client:
            keys["material"] = call("materials/demo/osmosis")["material_key"]
            keys["pair"] = call("questions", {"concept": "osmosis"}, kind="material")["pair_key"]
            keys["session"] = call("sessions", {"mode": "mock", "language": "hi"},
                                   kind="pair")["session_key"]
            token = keys["session"]
            assert client.get("sessions", headers={"x-session-key": keys["pair"]}).status_code == 404
            assert client.get("sessions", headers={"x-session-key": secrets.token_urlsafe()}).status_code == 404
            try:
                with store.edit(token):
                    call("sessions/start")
            except Problem as exc:
                assert exc.status == 409
            else:
                raise AssertionError("Stale write succeeded")
            with ThreadPoolExecutor(max_workers=2) as pool:
                def submit(_):
                    return client.post("sessions/application", json={"text": answer},
                                       headers={"x-session-key": token}).status_code
                assert sorted(pool.map(submit, range(2))) == [200, 409]
            call("sessions/reveal")
            call("sessions/terminology", {"text": "evaporation"})
            call("sessions/evaluate")
            call("sessions/continue")
            call("learning/select", {"choice": "both"})
            term = call("learning/termbridge")
            visual = call("learning/personaclass", {"format": "visual"})
            call("learning/bridgeback/start")
            call("learning/bridgeback/application", {"text": "Y to X because X has more sugar."})
            print("PASS private API, ownership, stale writes, concurrent submissions and lessons", flush=True)

        with server() as client:
            assert call("materials", method="GET", kind="material")["title"] == "Osmosis"
            assert store.get("pair", keys["pair"])[0].concept == "osmosis"
            s = store.get("session", token)
            assert s.application == answer and s.terminology == "evaporation"
            assert s.evidence.application.quote == answer and s.finding.outcome == "LIKELY_LANGUAGE_GAP"
            assert s.lessons["term_only"] == term and s.lessons["visual"] == visual
            assert s.transfer.application.startswith("Y to X")
            progress = call("learning/progress", method="GET")
            assert progress["stage"] == "bridgeback"
            assert progress["assessment"]["state"] == "APPLICATION_SUBMITTED"
            call("learning/bridgeback/application", {"text": "duplicate"}, status=409)
            call("learning/outcomes", method="GET", status=409)
            for step in ("reveal", "terminology", "evaluate", "continue"):
                call("learning/bridgeback/" + step, {"text": "osmosis"} if step == "terminology" else None)
            outcome = call("learning/outcomes", method="GET")
            assert outcome["completed"] and outcome["initial"]["terminology"] == 0
            assert outcome["final"]["concept"] == outcome["final"]["terminology"] == 2
            print("PASS API restart, material, pair, Hindi, evidence, finding, TermBridge, PersonaClass and BridgeBack", flush=True)

        with server() as client:
            assert call("learning/outcomes", method="GET") == outcome
            call("sessions", method="DELETE")
            call("sessions", method="GET", status=404)
            call("questions", method="DELETE", kind="pair")
            store.execute("UPDATE bridge_private.resources SET expires_at=now() "
                          "WHERE kind='material' AND key_hash=%s RETURNING revision",
                          (digest(keys["material"]),))
            call("materials", method="GET", kind="material", status=404)
            call("materials", method="DELETE", kind="material")
            for kind, key in keys.items():
                assert store.execute("SELECT 1 FROM bridge_private.resources WHERE kind=%s AND key_hash=%s",
                                     (kind, digest(key))) is None
            print("PASS second restart, learning outcomes, expiry and deletion")
            keys.clear()
    finally:
        try:
            for kind, key in keys.items():
                store.delete(kind, key)
        finally:
            store.close()


if __name__ == "__main__":
    run()
