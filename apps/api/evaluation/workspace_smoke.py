"""Opt-in destructive setup for a NEW disposable loopback PostgreSQL cluster only."""
import os
from pathlib import Path
from runpy import run_path

import psycopg
import pytest

from app import workspaces as ws
from app.materials import Problem
from app.storage import Postgres, digest


def run():
    url = os.environ.pop("BRIDGE_TEST_DB_URL")
    params = psycopg.conninfo.conninfo_to_dict(url)
    if params.get("host") != "127.0.0.1" or params.get("hostaddr", "127.0.0.1") != "127.0.0.1":
        raise RuntimeError("Disposable loopback database required")
    helpers = run_path("tests/test_workspaces.py")
    with psycopg.connect(url, sslmode="require", autocommit=True) as admin:
        if admin.execute("SELECT to_regnamespace('bridge_private')").fetchone()[0]:
            raise RuntimeError("Expected an empty test database")
        admin.execute("CREATE ROLE anon")
        admin.execute("CREATE ROLE authenticated")
        for name in ("001_learning", "002_hosted_access", "003_workspaces"):
            admin.execute(Path(f"../../db/migrations/{name}.sql").read_text(encoding="utf-8-sig"))
        for role in ("anon", "authenticated"):
            assert not admin.execute(
                "SELECT has_table_privilege(%s,'bridge_private.workspaces','SELECT')",
                (role,)).fetchone()[0]
        stores = [Postgres(url, hosted=True, local_smoke=True) for _ in range(2)]
        first, other = stores
        for store in stores:
            store.start()
        try:
            helpers["recovery_contract"](first, lambda: other)
            helpers["clarification_contract"](first, lambda: other)
            deleted = helpers["setup"](first)
            with pytest.raises(Problem) as racing:
                with ws.lease(first, deleted, attaching=True):
                    ws.remove(other, deleted)
            assert racing.value.status == 409
            assert not admin.execute("SELECT 1 FROM bridge_private.resources WHERE key_hash=%s",
                                     (digest(deleted),)).fetchone()
            key = helpers["setup"](first)
            h = digest(key)
            with pytest.raises(Problem) as stale:
                with ws.lease(first, key, attaching=True) as pending:
                    pending.page = 1
                    with pytest.raises(Problem) as busy:
                        helpers["attach"](other, key)
                    assert busy.value.status == 409
                    admin.execute("UPDATE bridge_private.workspaces SET lease_until=now() "
                                  "WHERE handle_hash=%s", (h,))
                    helpers["attach"](other, key)
            assert stale.value.status == 409
            assert ws.lookup(first, key)["revision"] == 1
            with pytest.raises(Problem) as invalid:
                with ws.lease(first, key):
                    admin.execute("UPDATE bridge_private.resources SET revision=revision+1 "
                                  "WHERE kind='session' AND key_hash=%s", (h,))
            assert invalid.value.status == 409
            assert ws.lookup(other, key)["revision"] == 1
            with pytest.raises(Problem) as revoked:
                with ws.lease(first, key):
                    ws.remove(other, key)
            assert revoked.value.status == 409
            assert not admin.execute("SELECT 1 FROM bridge_private.resources WHERE key_hash=%s",
                                     (h,)).fetchone()
            key = helpers["setup"](first)
            admin.execute("UPDATE bridge_private.workspaces SET expires_at=now() WHERE handle_hash=%s",
                          (digest(key),))
            with pytest.raises(Problem) as expired:
                ws.lookup(other, key)
            assert expired.value.status == 404
            admin.execute("SELECT bridge_private.purge_expired()")
            print("PostgreSQL workspace checks passed")
        finally:
            for store in stores:
                store.close()


if __name__ == "__main__":
    run()
