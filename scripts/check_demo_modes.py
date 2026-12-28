"""Loopback-only integration check against a production Next build and memory API."""
import hmac
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import httpx

APPS = Path(__file__).resolve().parents[1] / "apps"
HOST = "127.0.0.1"


def port():
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


@contextmanager
def service(app, command, env, number):
    with subprocess.Popen(command, cwd=APPS / app, env=env) as proc:
        try:
            for _ in range(150):
                if proc.poll() is not None:
                    raise RuntimeError(f"{app} exited during startup")
                try:
                    with socket.create_connection((HOST, number), timeout=0.1):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise TimeoutError(app)
            yield
        finally:
            proc.terminate()


class InvalidEvidence(BaseHTTPRequestHandler):
    proof = None

    def do_GET(self):
        if self.path == "/offline-demo":
            self.send_response(200)
            self.send_header("X-Bridge-Mode", "0" if self.server.mode == "1" else "1")
            self.end_headers()
            self.wfile.write(b"{}")
            return
        assert "X-Bridge-Gateway" not in self.headers
        assert self.headers["X-Bridge-Nonce"] != "0" * 32
        self.send_response(204)
        if self.proof == "signed":
            nonce = self.headers["X-Bridge-Nonce"]
            message = f"bridge-mode:v1:{nonce}:{self.server.mode}"
            self.server.last = hmac.digest(self.server.key, message.encode(), "sha256").hex()
            self.send_header("X-Bridge-Proof", self.server.last)
        elif self.proof is not None:
            self.send_header("X-Bridge-Proof", self.proof)
        self.end_headers()


def main():
    api = port()
    env = {k: v for k, v in os.environ.items() if k.upper() in {
        "PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP", "PATHEXT",
        "LOCALAPPDATA", "USERPROFILE", "HOME",
    }}
    env.update(BRIDGE_ENV="test", BRIDGE_GATEWAY_TOKEN=secrets.token_hex(32),
               NEXT_TELEMETRY_DISABLED="1", API_BASE_URL=f"http://{HOST}:{api}")
    forged = {"X-Bridge-Mode": "1", "X-Bridge-Proof": "a" * 64,
              "X-Bridge-Gateway": "untrusted", "X-Bridge-Nonce": "0" * 32}
    for mode in ("1", "0"):
        web = port()
        command = ["node", "node_modules/next/dist/bin/next", "start", "-H", HOST, "-p", str(web)]
        with service("web", command, dict(env, BRIDGE_RESTRICTED_DEMO=mode), web), httpx.Client(
            base_url=f"http://{HOST}:{web}", trust_env=False, timeout=10, headers=forged,
        ) as client:
            def check(path, status, headers=None):
                r = client.get(path, headers=headers)
                assert r.status_code == status, (mode, path, status, r.status_code)
                assert env["BRIDGE_GATEWAY_TOKEN"] not in r.text + str(r.headers)
                return r

            for backend in ("0", "1"):
                command = [sys.executable, "-B", "-m", "uvicorn", "app.main:app",
                           "--host", HOST, "--port", str(api), "--no-access-log"]
                with service("api", command, dict(env, BRIDGE_RESTRICTED_DEMO=backend), api):
                    expected = 200 if mode == backend else 503
                    check("/ready", expected)
                    check("/offline-demo", expected)
                    data = check("/api/offline-demo", expected)
                    if expected == 200:
                        assert data.json()["topic"] == "osmosis"
                    check("/learn", 404 if mode == "1" else expected)
                    for name, value in (("x-middleware-subrequest", "proxy:" * 5 + "proxy"),
                                        ("x-middleware-rewrite", "/offline-demo"),
                                        ("x-matched-path", "/offline-demo"),
                                        ("x-invoke-path", "/offline-demo"),
                                        ("x-now-route-matches", "path=offline-demo")):
                        if mode == "1" or expected == 503:
                            check("/learn", 404 if mode == "1" else 503, {name: value})
                            reverse = {name: "/learn" if value.startswith("/") else value}
                            page = check("/offline-demo", expected, reverse)
                            if expected == 200:
                                assert "offline-demo-banner" in page.text
                            check("/api/resume", 404 if mode == "1" else 503, {name: value})
                check("/ready", 503)
                check("/offline-demo", 503)
                check("/api/offline-demo", 503)

            with HTTPServer((HOST, api), InvalidEvidence) as fake:
                thread = threading.Thread(target=fake.serve_forever, daemon=True)
                thread.start()
                try:
                    fake.key = env["BRIDGE_GATEWAY_TOKEN"].encode()
                    fake.mode = mode
                    InvalidEvidence.proof = "signed"
                    check("/ready", 200)
                    check("/api/offline-demo", 503)
                    for proof in (None, "invalid", "a" * 64, fake.last):
                        InvalidEvidence.proof = proof
                        check("/ready", 503)
                        check("/offline-demo", 503)
                        check("/api/offline-demo", 503)
                finally:
                    fake.shutdown()
                    thread.join()
    for mode in (None, "0"):
        web = port()
        command = ["node", "node_modules/next/dist/bin/next", "start", "-H", HOST, "-p", str(web)]
        staging = dict(env, BRIDGE_ENV="staging")
        if mode is not None:
            staging["BRIDGE_RESTRICTED_DEMO"] = mode
        with service("web", command, staging, web):
            assert httpx.get(f"http://{HOST}:{web}/icon.svg", trust_env=False).status_code == 503
    print("Mode matrix passed")


if __name__ == "__main__":
    main()
