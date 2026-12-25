"""Anonymous workspace invariants, with a shared contract for disposable PostgreSQL."""
from copy import deepcopy

import pytest
import asyncio
import httpx

from app import learning, routes, workspaces as ws
from app.content import DEMOS
from app.main import app
from app.materials import Problem
from app.questions import predefined
from app.storage import Memory, encode
from app.workflow import Session, transition


def setup(store):
    material = store.put("material", DEMOS["osmosis"])
    handle = ws.register(store, material, dict(id="synthetic", page=1, language="en"))
    return ws.internal_key(handle)


def attach(store, key):
    with ws.lease(store, key, attaching=True) as pending:
        session = Session(predefined("osmosis"), False)
        transition(session, "start")
        pending.attach(session, 1)


def reopen_memory(store):
    """Create a new store facade over the same persisted test backing state."""
    reopened = Memory()
    reopened.records = store.records
    reopened.lock = store.lock
    return reopened


def recovery_contract(store, reopen):
    key = setup(store)
    assert not ws.lookup(reopen(), key)["attached"]
    attach(store, key)
    with pytest.raises(Problem) as duplicate:
        attach(store, key)
    assert duplicate.value.status == 409

    def expiry_snapshot():
        material = store.records["workspace", key][1]["material"]
        return {
            token: store.records[token][0]
            for token in (
                ("material", material),
                ("workspace", key),
                ("session", key),
            )
        }

    def restore(stage, revision):
        before = deepcopy(encode("session", store.get("session", key)))
        metadata = ws.lookup(store, key)
        assert metadata["revision"] == revision
        expiry = expiry_snapshot()
        other = reopen()
        s = other.get("session", key)
        assert learning.stage(s) == stage
        if stage in ("check", "results"):
            learning.check_snapshot(s)
        else:
            learning.workspace(s)
        assert before == encode("session", s) == encode("session", other.get("session", key))
        assert ws.lookup(other, key) == metadata
        assert expiry == {
            token: other.records[token][0] for token in expiry
        }
        assert not s.calls
        assert not s.transfer or not s.transfer.calls
        return before

    revision = 1
    restore("check", revision)
    for action, text in (("application", "Water moves from A to B because B has more sugar."),
                         ("reveal", ""), ("terminology", "evaporation"),
                         ("evaluate", ""), ("continue", "")):
        with ws.lease(store, key) as pending:
            transition(pending.session(), action, text)
        revision += 1
        saved = restore("results" if action == "continue" else "check", revision)
        if action == "terminology":
            assert saved["finding"] is None and ws.lookup(store, key)["revision"] == 4
    baseline = saved
    for stage, op in (("selected", lambda s: learning.select(s, "term_only")),
                      ("lesson", lambda s: learning.teach(s, "term_only")),
                      ("ready", lambda s: learning.finish(s, "term_only"))):
        with ws.lease(store, key) as pending:
            op(pending.session())
        revision += 1
        restore(stage, revision)
    for action, text in (("start", ""), ("application", "Y to X because X has more sugar."),
                         ("reveal", ""), ("terminology", "osmosis"),
                         ("evaluate", ""), ("continue", "")):
        with ws.lease(store, key) as pending:
            learning.bridge(pending.session(), action, text)
        revision += 1
        saved = restore("complete" if action == "continue" else "bridgeback", revision)
        for field in ("application", "terminology", "finding", "evidence", "history"):
            assert saved[field] == baseline[field]


def clarification_contract(store, reopen):
    key = setup(store)
    attach(store, key)
    for action, answer in (("application", "A to B"), ("reveal", ""),
                           ("terminology", "osmosis"), ("evaluate", ""), ("continue", "")):
        with ws.lease(store, key) as pending:
            transition(pending.session(), action, answer)
    saved = deepcopy(encode("session", store.get("session", key)))
    snapshot = learning.check_snapshot(reopen().get("session", key))
    assert snapshot["clarification"] == "pending" and "diagnosis" not in snapshot
    assert saved == encode("session", store.get("session", key))
    with ws.lease(store, key) as pending:
        transition(pending.session(), "clarification", "Synthetic clarification")
    resumed = reopen().get("session", key)
    assert resumed.state == "TERMINOLOGY_SUBMITTED"
    assert resumed.application == "A to B" and resumed.terminology == "osmosis"
    assert resumed.clarification == "Synthetic clarification" and not resumed.calls


def test_clarification_recovery():
    store = Memory()
    clarification_contract(store, lambda: reopen_memory(store))


def test_recovery_contract():
    store = Memory()
    recovery_contract(store, lambda: reopen_memory(store))


def test_failed_owner_cannot_commit_or_release_successor():
    store = Memory()
    key = setup(store)
    attach(store, key)
    with pytest.raises(Problem) as error:
        with ws.lease(store, key) as pending:
            pending.session().application = "stale"
            with pytest.raises(Problem) as busy:
                with ws.lease(store, key):
                    pytest.fail()
            assert busy.value.status == 409
            store.records["workspace", key][1]["deadline"] = 0
            with ws.lease(store, key) as newer:
                transition(newer.session(), "application", "locked")
    assert error.value.status == 409
    assert store.get("session", key).application == "locked"
    with pytest.raises(Problem) as stale:
        with ws.lease(store, key, expected=1):
            pytest.fail()
    assert stale.value.code == "concurrent_request"
    with pytest.raises(Problem):
        ws.remove(store, key, revision=1)
    with pytest.raises(Problem):
        with ws.lease(store, key):
            ws.remove(store, key)
    assert ("session", key) not in store.records


def test_deleted_setup_cannot_attach_and_expired_setup_cannot_restore():
    store = Memory()
    key = setup(store)
    with pytest.raises(Problem):
        with ws.lease(store, key, attaching=True) as pending:
            ws.remove(store, key)
            pending.attach(Session(predefined("osmosis"), False), 1)
    assert ("session", key) not in store.records
    other = setup(store)
    store.records["workspace", other] = (0, {})
    with pytest.raises(Problem) as expired:
        ws.lookup(store, other)
    assert expired.value.status == 404


def test_private_routes(monkeypatch):
    monkeypatch.setattr(routes, "store", Memory())
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "test-only")
    async def check():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://test") as client:
            path = "/v2/workspaces"
            assert (await client.get(path)).status_code == 403
            client.headers["X-Bridge-Gateway"] = "test-only"
            material = (await client.post("/v2/materials/demo/osmosis")).json()["material_key"]
            response = await client.post(path, json={"language": "hi", "demo": "osmosis"},
                                   headers={"X-Material-Key": material})
            handle = response.json()["handle"]
            client.headers["X-Workspace-Key"] = "forged"
            assert (await client.get(path)).status_code == 404
            client.headers["X-Workspace-Key"] = handle
            assert (await client.post(path+"/attach", json={"concept": "osmosis", "page": 1})).is_success
            session = (await client.get(path)).json()["sessionKey"]
            assert session != handle
            assert (await client.get("/v2/sessions/check", headers={"X-Session-Key": handle})).status_code == 404
            assert (await client.get("/v2/sessions/check", headers={"X-Session-Key": session})).is_success
            assert (await client.delete(path)).is_success
            assert (await client.get(path)).status_code == 404
            assert (await client.get("/v2/sessions/check", headers={"X-Session-Key": session})).status_code == 404
            def outage(*args):
                raise Problem(503, "Storage unavailable")
            monkeypatch.setattr(ws, "lookup", outage)
            assert (await client.get(path)).status_code == 503
            monkeypatch.delenv("BRIDGE_GATEWAY_TOKEN")
            assert (await client.get(path)).status_code == 403
    asyncio.run(check())


def replacement_contract(store):
    old = setup(store)
    attach(store, old)
    before = ws.lookup(store, old)
    revision = before["revision"]
    material = store.put("material", DEMOS["derivative"])
    saved = encode("session", store.get("session", old))
    for token, version in ((material, revision - 1), ("missing-material", revision)):
        with pytest.raises(Problem) as failed:
            ws.register(store, token, {}, old, version)
        assert failed.value.status in (404, 409)
        assert ws.lookup(store, old) == before
        assert encode("session", store.get("session", old)) == saved
    with pytest.raises(Problem) as busy:
        with ws.lease(store, old):
            ws.register(store, material, {}, old, revision)
    assert busy.value.status == 409
    assert ws.lookup(store, old) == before
    new = ws.internal_key(ws.register(store, material, {}, old, revision))
    assert ws.lookup(store, new)["revision"] == 0
    with pytest.raises(Problem) as gone:
        ws.lookup(store, old)
    assert gone.value.status == 404
    assert encode("session", store.get("session", old)) == saved
    return old, new, material


def test_atomic_replacement():
    store = Memory()
    old, new, material = replacement_contract(store)
    assert [k for kind, k in store.records if kind == "workspace"] == [new]
    assert store.records["workspace", new][0] == store.records["material", material][0]
    assert ("session", old) in store.records


def test_replacement_headers_must_match(monkeypatch):
    store = Memory()
    monkeypatch.setattr(routes, "store", store)
    material = store.put("material", DEMOS["osmosis"])
    for handle, revision in (("private-old", None), (None, 1)):
        with pytest.raises(Problem) as failed:
            routes.bind(routes.Registration(language="en", previous_revision=revision), material, handle)
        assert failed.value.status == 422 and "private-old" not in failed.value.detail
    assert list(store.records) == [("material", material)]
