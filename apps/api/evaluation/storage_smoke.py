"""Run only on an isolated test database, never an existing production instance."""
import os
from pathlib import Path
import psycopg

from app.content import DEMOS
from app.learning import bridge, select, teach, outcomes
from app.materials import Problem
from app.questions import predefined
from app.storage import Postgres, digest
from app.workflow import Session, transition


def run(url):
    store = Postgres(url)
    with psycopg.connect(url, sslmode="require", autocommit=True) as db:
        if db.execute("SELECT to_regclass('bridge_private.resources')").fetchone()[0]:
            raise RuntimeError("Use a fresh test database")
        db.execute(Path("../../db/migrations/001_learning.sql").read_text(encoding="utf-8-sig"))
        pair = predefined("osmosis")
        for kind, obj in (("material", DEMOS["osmosis"]), ("pair", (pair, False))):
            token = store.put(kind, obj)
            assert store.get(kind, token) == obj
            store.delete(kind, token)
        key = store.put("session", Session(pair, False))
        try:
            with store.edit(key) as stale:
                with store.edit(key) as current:
                    transition(current, "start")
                transition(stale, "start")
        except Problem as exc:
            assert exc.status == 409
        else:
            raise AssertionError("Stale update accepted")
        for action, text in (("application", "पानी A से B जाएगा क्योंकि B में चीनी अधिक है।"),
                             ("reveal", ""), ("terminology", "evaporation"),
                             ("evaluate", ""), ("continue", "")):
            with store.edit(key) as s:
                transition(s, action, text)
        with store.edit(key) as s:
            select(s, "both")
            teach(s, "term_only")
            teach(s, "visual")
        for action, text in (("start", ""), ("application", "Y to X because X has more sugar."),
                             ("reveal", ""), ("terminology", "osmosis"),
                             ("evaluate", ""), ("continue", "")):
            with store.edit(key) as s:
                bridge(s, action, text)
        restored = Postgres(url).get("session", key)
        assert outcomes(restored)["final"]["terminology"] == 2
        assert restored.lessons["visual"]["visual"]["svg"].startswith("<svg")
        assert restored.application.startswith("पानी")
        store.delete("session", key)
        expired = store.put("session", Session(pair, False))
        db.execute("UPDATE bridge_private.resources SET expires_at=now() WHERE key_hash=%s",
                   (digest(expired),))
        for token in (expired, key):
            try:
                store.get("session", token)
            except Problem as exc:
                assert exc.status == 404
            else:
                raise AssertionError("Expired or deleted token accepted")
        db.execute("SELECT bridge_private.purge_expired()")
        assert db.execute("SELECT count(*) FROM bridge_private.resources").fetchone()[0] == 0
        print("PASS migration, material, pair, stale write rejection, baseline, lessons, "
              "transfer, restore, expiry, deletion and purge")


if __name__ == "__main__":
    run(os.environ["BRIDGE_TEST_DB_URL"])
