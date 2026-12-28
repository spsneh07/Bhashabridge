"""Exercise production web readiness against a disposable memory API over TLS."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_demo_modes import HOST, port, service

env = {k: v for k, v in os.environ.items() if k.upper() in {
    "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "HOME", "USERPROFILE", "LOCALAPPDATA",
}}
env.update(BRIDGE_ENV="test", BRIDGE_RESTRICTED_DEMO="1",
           NEXT_TELEMETRY_DISABLED="1", BRIDGE_GATEWAY_TOKEN=secrets.token_hex(32))
api = port()
with tempfile.TemporaryDirectory() as tmp:
    key, cert = (str(Path(tmp) / name) for name in ("key.pem", "cert.pem"))
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                    "-keyout", key, "-out", cert, "-days", "1", "-subj", "/CN=localhost",
                    "-addext", "subjectAltName=IP:127.0.0.1"], check=True, stderr=subprocess.DEVNULL)
    with service("api", [sys.executable, "-B", "-m", "uvicorn", "app.main:app",
                         "--host", HOST, "--port", str(api), "--no-access-log",
                         "--ssl-keyfile", key, "--ssl-certfile", cert], env, api):
        for trusted, expected in [(False, 503), (True, 200)]:
            web = port()
            settings = dict(env, API_BASE_URL=f"https://{HOST}:{api}")
            if trusted:
                settings["NODE_EXTRA_CA_CERTS"] = cert
            with service("web", ["node", "node_modules/next/dist/bin/next", "start",
                                 "-H", HOST, "-p", str(web)], settings, web):
                response = httpx.get(f"http://{HOST}:{web}/ready", trust_env=False, timeout=10)
                assert response.status_code == expected, response.status_code
print("Untrusted TLS rejected and trusted TLS ready")
