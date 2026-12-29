import runpy
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import learning, live, main, routes, workflow


@pytest.mark.parametrize("script", ["instrumented_live_api", "mock_qa_api"])
def test_qa_is_local_only(script, monkeypatch, tmp_path):
    scripts = Path(__file__).resolve().parents[3] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    for key in ("RENDER", "BRIDGE_RUNTIME_DB_URL", "SUPABASE_DB_URL", "BRIDGE_MIGRATION_DB_URL",
                "BRIDGE_TEST_DB_URL", "NEXT_PUBLIC_BRIDGE_RUNTIME_DB_URL", "NODE_ENV", "APP_ENV", "ENVIRONMENT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("BRIDGE_ENV", "test")
    path = str(scripts / f"{script}.py")
    for key, value in (("BRIDGE_ENV", "staging"), ("APP_ENV", "production"),
                       ("RENDER", "true"), ("BRIDGE_RUNTIME_DB_URL", "unused")):
        with monkeypatch.context() as unsafe:
            unsafe.setenv(key, value)
            with pytest.raises(RuntimeError, match="QA requires"):
                runpy.run_path(path)
    monkeypatch.delenv("BRIDGE_GATEWAY_TOKEN", raising=False)
    production = TestClient(main.app, client=("127.0.0.1", 1234))
    for endpoint in ("/_qa/http-count", "/_qa/latest-scenario"):
        assert production.get(endpoint).status_code == 404
    app = FastAPI()
    monkeypatch.setattr(main, "app", app)
    monkeypatch.setenv("STAGE2C_HTTP_LOG", str(tmp_path / "http.jsonl"))
    monkeypatch.setenv("GEMINI_API_KEY", "offline")
    # Restore the launcher?s process-wide provider patches after this test.
    monkeypatch.setattr(live.Gemini, "allow_recovery", live.Gemini.allow_recovery)
    monkeypatch.setattr(live.Gemini, "ask", live.Gemini.ask)
    monkeypatch.setattr(live.Gemini, "_request", live.Gemini._request)
    for module in (learning, routes, workflow):
        monkeypatch.setattr(module, "Gemini", module.Gemini)
    monkeypatch.setattr(routes, "store", workflow.Memory())
    runpy.run_path(path)
    for env, host, status in (("production", "127.0.0.1", 404), ("test", "192.0.2.1", 403),
                              ("development", "127.0.0.1", 200), ("test", "::1", 200)):
        monkeypatch.setenv("BRIDGE_ENV", env)
        client = TestClient(app, client=(host, 1234))
        for endpoint in ("/_qa/http-count", "/_qa/latest-scenario"):
            assert client.get(endpoint, headers={"X-Forwarded-For": "127.0.0.1"}).status_code == status
