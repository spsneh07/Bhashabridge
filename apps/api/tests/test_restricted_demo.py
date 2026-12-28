import asyncio

import httpx
import pytest

from app import routes
from app.main import app
from app.offline_demo import LANGUAGES, TOPICS


@pytest.fixture
def restricted(monkeypatch):
    for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "BRIDGE_ENABLE_OHMS_LAW",
                "BRIDGE_ENABLE_LIMITING_REACTANT", "NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW",
                "NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("BRIDGE_ENV", "staging")
    monkeypatch.setenv("BRIDGE_RESTRICTED_DEMO", "1")
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "x" * 64)
    monkeypatch.setattr(routes, "RESTRICTED_DEMO", routes.restricted_demo())
    assert routes.RESTRICTED_DEMO


@pytest.mark.parametrize("name,value", [
    ("BRIDGE_RESTRICTED_DEMO", "0"),
    ("BRIDGE_RESTRICTED_DEMO", None), ("BRIDGE_RESTRICTED_DEMO", "yes"),
    ("BRIDGE_RESTRICTED_DEMO", ""), ("BRIDGE_GATEWAY_TOKEN", "short"),
    ("GEMINI_API_KEY", "fake"), ("GOOGLE_API_KEY", "fake"),
    ("BRIDGE_ENABLE_OHMS_LAW", "1"), ("BRIDGE_ENABLE_LIMITING_REACTANT", "true"),
    ("NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW", "1"),
    ("NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT", "1"),
])
def test_conflicts(restricted, monkeypatch, name, value):
    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)
    with pytest.raises(RuntimeError, match="Invalid restricted demo configuration"):
        routes.restricted_demo()


def test_restricted_surface(restricted, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected provider or storage operation")

    monkeypatch.setattr(routes.Gemini, "__init__", forbidden)
    for method in ("put", "get", "edit", "delete"):
        monkeypatch.setattr(routes.store, method, forbidden)

    async def check():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://test") as client:
            assert (await client.get("/health")).status_code == 200
            assert (await client.get("/offline-demo")).status_code == 403
            assert (await client.get("/internal/mode", headers={
                "X-Bridge-Nonce": "a" * 32, "X-Bridge-Mode": "1",
            })).status_code == 403
            client.headers["X-Bridge-Gateway"] = "x" * 64
            assert (await client.get("/internal/mode")).status_code == 403
            for path in ("/internal/mode/", "/docs", "/openapi.json", "/diagnose", "/v2/workspaces",
                         "/v2/materials/pdf", "/v2/sessions/evaluate", "/%76%32/workspaces",
                         "/offline-demo/", "/offline-demo%2f..%2fv2/workspaces"):
                for method in ("GET", "POST", "DELETE"):
                    assert (await client.request(method, path)).status_code == 404
            for path in ("/health", "/offline-demo"):
                assert (await client.post(path)).status_code == 404
            for topic in TOPICS:
                for lang in LANGUAGES:
                    r = await client.get("/offline-demo", params={"topic": topic, "lang": lang})
                    assert r.status_code == 200 and "set-cookie" not in r.headers
                    assert (r.json()["topic"], r.json()["language"]) == (topic, lang)

    asyncio.run(check())
