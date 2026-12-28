"""Read-only HTTPS checks. Run only against an approved synthetic Access application."""
import http.client
import json
import os
import re
import ssl
import time

HOST = "demo.example.invalid"
TLS = ssl.create_default_context()


def check(path, expected, method="GET", authenticated=True, headers=None, body=None):
    request = dict(headers or {})
    if authenticated:
        request["Cookie"] = "CF_Authorization=" + os.environ["REVIEWER_JWT"]
    conn = http.client.HTTPSConnection(HOST, timeout=10, context=TLS)
    try:
        conn.request(method, path, body, request)
        response = conn.getresponse()
        if response.status not in expected:
            raise SystemExit(f"{method} {path} unexpected HTTP {response.status}")
        if response.status == 200 and (
            response.getheader("Set-Cookie") or
            "no-store" not in response.getheader("Cache-Control", "") or
            any(k.lower().startswith("x-bridge-") for k, _ in response.getheaders())
        ):
            raise SystemExit("Unexpected cookie, cache policy or internal header")
        return response.read(2_000_000)
    finally:
        conn.close()


def main():
    page = "/offline-demo"
    check(page, {302, 401, 403}, authenticated=False)
    html = check(page, {200}, headers={"X-Bridge-Gateway": "fake", "RSC": "1"})
    assets = set(re.findall(rb'(?:src|href)="(/_next/static/[^"]+)"', html))
    if not assets:
        raise SystemExit("No static assets found")
    for asset in assets:
        check(asset.decode("ascii"), {200})
    check(page, {200}, "HEAD")
    check("/icon.svg", {200})
    for path in ("/", "/ready", "/health", "/internal/mode", "/learn", "/api/material",
                 "/offline-demo.js", "/%6fffline-demo", "/x/../offline-demo",
                 "/_next/static/a.map", "/api/offline-demo?extra=1"):
        check(path, {400, 403, 404})
    check(page, {403, 405}, "OPTIONS")
    check(page, {400, 403}, headers={"X-HTTP-Method-Override": "POST"})
    check(page, {400, 403, 413}, body=b"x")
    check(page, {400, 403, 413}, body=iter([b'x']))
    for topic in ("osmosis", "derivative", "ohms_law", "limiting_reactant"):
        for lang in ("en", "hi", "hinglish"):
            data = json.loads(check(f"/api/offline-demo?topic={topic}&lang={lang}", {200}))
            if data["topic"] != topic or data["language"] != lang:
                raise SystemExit("Wrong synthetic fixture")
            time.sleep(2.2)
    print("HTTPS probes and 12 fixtures passed")


if __name__ == "__main__":
    main()
