from unittest.mock import MagicMock

import pytest
import psycopg

from app.materials import Problem
from app.storage import Memory, Postgres, configured_store, verify_runtime


DSN = "postgresql://bridge_app:synthetic@db.example.invalid/example?sslmode=verify-full"


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    for key in ("BRIDGE_ENV", "NODE_ENV", "APP_ENV", "ENVIRONMENT", "RENDER", "BRIDGE_GATEWAY_TOKEN", "BRIDGE_DB_CA_FILE",
                "BRIDGE_RUNTIME_DB_URL", "BRIDGE_MIGRATION_DB_URL", "SUPABASE_DB_URL",
                "BRIDGE_TEST_DB_URL", "NEXT_PUBLIC_BRIDGE_RUNTIME_DB_URL"):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture
def runtime(monkeypatch, tmp_path):
    ca = tmp_path / "test.pem"
    ca.write_text("test path only")
    monkeypatch.setenv("BRIDGE_ENV", "production")
    monkeypatch.setenv("BRIDGE_RUNTIME_DB_URL", DSN)
    monkeypatch.setenv("BRIDGE_DB_CA_FILE", str(ca))
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "a" * 64)
    return ca


def test_offline_without_dsn(monkeypatch):
    monkeypatch.delenv("SUPABASE_DB_URL", raising=False)
    assert isinstance(configured_store(), Memory)


@pytest.mark.parametrize("url", ["", "not-a-dsn", "postgresql://localhost/example?sslmode=disable"])
def test_explicit_invalid_configuration_fails_closed(monkeypatch, url):
    monkeypatch.setenv("SUPABASE_DB_URL", url)
    with pytest.raises(RuntimeError, match="Invalid hosted database configuration"):
        configured_store()


def test_outage_fails_closed_and_redacts_details(monkeypatch, runtime):
    store = configured_store()
    assert isinstance(store, Postgres)
    monkeypatch.setattr(store.pool, "open", lambda: None)

    def unavailable():
        raise psycopg.OperationalError("sensitive failure")

    monkeypatch.setattr(store.pool, "connection", unavailable)
    with pytest.raises(Problem) as error:
        store.get("session", "unknown")
    assert error.value.status == 503
    assert "sensitive" not in error.value.detail
    with pytest.raises(RuntimeError, match="Hosted storage unavailable"):
        store.start()

@pytest.mark.parametrize("name,value", [
    ("BRIDGE_ENV", "production"), ("BRIDGE_ENV", "staging"), ("BRIDGE_ENV", "typo"),
    ("RENDER", "true"), ("NODE_ENV", "production"), ("APP_ENV", "prod"),
])
def test_no_volatile_deployment(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(RuntimeError):
        configured_store()


@pytest.mark.parametrize("value", [
    "", DSN.split("?")[0], DSN.replace("verify-full", "require"),
    DSN.replace("verify-full", "verify-ca"), DSN.replace("verify-full", "disable"),
    DSN.replace("bridge_app", "postgres"), DSN.replace("bridge_app", "bridge_runtime"),
    DSN + "&options=unsafe", DSN + "&hostaddr=127.0.0.1",
])
def test_reject_insecure_runtime(monkeypatch, runtime, value):
    monkeypatch.setenv("BRIDGE_RUNTIME_DB_URL", value)
    with pytest.raises(RuntimeError) as caught:
        configured_store()
    assert "synthetic" not in str(caught.value)


@pytest.mark.parametrize("key", ["SUPABASE_DB_URL", "BRIDGE_MIGRATION_DB_URL",
                                 "BRIDGE_TEST_DB_URL", "NEXT_PUBLIC_BRIDGE_RUNTIME_DB_URL",
                                 "BRIDGE_DB_CA_FILE", "BRIDGE_GATEWAY_TOKEN"])
def test_reject_mixed_credentials_or_missing_controls(monkeypatch, runtime, key):
    monkeypatch.setenv(key, "invalid")
    with pytest.raises(RuntimeError):
        configured_store()


def test_verified_pool(monkeypatch, runtime):
    pool = MagicMock()
    monkeypatch.setattr("app.storage.ConnectionPool", pool)
    monkeypatch.setenv("BRIDGE_RUNTIME_DB_URL", DSN.replace("bridge_app", "bridge_app.project1"))
    configured_store()
    options = pool.call_args.kwargs
    assert options["configure"] is verify_runtime and not options["open"]
    assert options["kwargs"]["sslmode"] == "verify-full"
    assert options["kwargs"]["sslrootcert"] == str(runtime)
    assert options["kwargs"]["gssencmode"] == "disable"


@pytest.mark.parametrize("login,access", [(False, True), (True, False), (True, True)])
def test_connection_gate(login, access):
    db = MagicMock()
    db.execute.return_value.fetchone.side_effect = [(login,), (access,)]
    if login and access:
        verify_runtime(db)
    else:
        with pytest.raises(RuntimeError, match="authorization failed"):
            verify_runtime(db)
    commands = [c.args[0] for c in db.execute.call_args_list]
    assert commands[0] == "SET TRANSACTION READ ONLY"
    assert ("SET LOCAL ROLE bridge_runtime" in commands) == login
    assert not any(q.startswith(("INSERT", "UPDATE", "DELETE")) for q in commands)


def test_catalog_errors_redacted():
    db = MagicMock()
    db.execute.side_effect = psycopg.OperationalError("sensitive connection detail")
    with pytest.raises(RuntimeError) as caught:
        verify_runtime(db)
    assert "sensitive" not in str(caught.value)


def test_loopback_exception_is_not_a_hosted_mode():
    with pytest.raises(RuntimeError):
        Postgres(DSN, hosted=True, local_smoke=True)
