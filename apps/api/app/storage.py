"""Private, capability-addressed PostgreSQL snapshots. Never hold a connection during AI calls."""
import os
import json
import re
from pathlib import Path
from contextlib import contextmanager
from hashlib import sha256
from secrets import token_urlsafe

import psycopg
from psycopg_pool import ConnectionPool
from psycopg.types.json import Jsonb

from .materials import Document, Problem
from .models import Application, Evidence, Finding, Observation
from .questions import Pair
from .semantic import AppliedEvidence, TermEvidence
from .workflow import Memory, Recovery, Session, State


def encode(kind, obj):
    if kind == "material":
        return obj.model_dump(mode="json")
    if kind == "pair":
        return dict(pair=obj[0].model_dump(mode="json"), generated=obj[1], fresh_demo=obj[2], construction=obj[3])
    data = {k: v for k, v in vars(obj).items()
            if k not in ("lock", "pair", "finding", "evidence", "transfer")}
    for key in ("pair", "finding", "evidence"):
        value = getattr(obj, key)
        data[key] = value.model_dump(mode="json", serialize_as_any=True) if value else None
    if obj.transfer:
        data["transfer"] = encode("session", obj.transfer)
    return data


def decode(kind, data):
    if kind == "material":
        return Document.model_validate_json(json.dumps(data))
    values = data.copy()
    values["pair"] = Pair.model_validate(data["pair"])
    if kind == "pair":
        return values["pair"], values["generated"], values.get("fresh_demo", False), values.get("construction")
    values["state"] = State(data["state"])
    if data["finding"]:
        values["finding"] = Finding.model_validate_json(json.dumps(data["finding"]))
    if data["evidence"]:
        ev = data["evidence"].copy()
        for key, plain, rich in (("application", Application, AppliedEvidence),
                                 ("terminology", Observation, TermEvidence)):
            model = rich if "details" in ev[key] else plain
            ev[key] = model.model_validate(ev[key])
        values["evidence"] = Evidence(**ev)
    if data.get("transfer"):
        values["transfer"] = decode("session", data["transfer"])
    return Session(**values)


def digest(key):
    return sha256(key.encode()).hexdigest()


def verify_runtime(db):
    """Validate every physical connection before admitting it to the pool."""
    try:
        with db.transaction():
            db.execute("SET TRANSACTION READ ONLY")
            db.execute("SET LOCAL statement_timeout = '8s'")
            db.execute("SET LOCAL search_path = pg_catalog")
            login = db.execute("""SELECT session_user = 'bridge_app' AND current_user = session_user
                AND NOT EXISTS (
                    SELECT FROM pg_roles r WHERE r.rolname IN ('bridge_app','bridge_runtime')
                    AND (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolreplication
                         OR (rolname='bridge_runtime' AND rolcanlogin)
                         OR (rolname='bridge_app' AND rolinherit)))
                AND NOT EXISTS (
                    SELECT FROM pg_roles WHERE rolname NOT IN ('bridge_app','bridge_runtime')
                    AND pg_has_role(session_user,oid,'MEMBER'))
                AND EXISTS (SELECT FROM pg_auth_members WHERE member='bridge_app'::regrole
                    AND roleid='bridge_runtime'::regrole AND set_option
                    AND NOT inherit_option AND NOT admin_option)
                AND NOT has_schema_privilege('bridge_private','USAGE')
                AND NOT has_database_privilege(current_database(),'CREATE')
                AND NOT EXISTS (SELECT FROM pg_auth_members
                    WHERE member='bridge_app'::regrole AND admin_option)
                AND NOT EXISTS (SELECT FROM pg_class WHERE relnamespace='bridge_private'::regnamespace
                    AND relowner IN ('bridge_app'::regrole,'bridge_runtime'::regrole))
                AND NOT EXISTS (SELECT FROM pg_proc WHERE pronamespace='bridge_private'::regnamespace
                    AND proowner IN ('bridge_app'::regrole,'bridge_runtime'::regrole))""").fetchone()
            if not login or not login[0]:
                raise ValueError()
            db.execute("SET LOCAL ROLE bridge_runtime")
            access = db.execute("""SELECT current_user='bridge_runtime'
                AND NOT has_schema_privilege('bridge_private','CREATE')
                AND NOT has_database_privilege(current_database(),'CREATE')
                AND NOT EXISTS (SELECT FROM pg_roles WHERE rolname IN ('anon','authenticated')
                    AND has_schema_privilege(oid,'bridge_private','USAGE'))
                AND NOT has_function_privilege('bridge_private.purge_expired()', 'EXECUTE')
                AND row_security_active('bridge_private.resources')
                AND row_security_active('bridge_private.workspaces')
                AND NOT EXISTS (
                    SELECT FROM (VALUES ('bridge_private.resources'), ('bridge_private.workspaces')) t(tbl)
                    CROSS JOIN (VALUES ('SELECT'), ('INSERT'), ('DELETE')) p(priv)
                    WHERE NOT has_table_privilege(tbl,priv))
                AND has_table_privilege('bridge_private.resources','UPDATE')
                AND NOT EXISTS (SELECT FROM pg_attribute
                    WHERE attrelid='bridge_private.workspaces'::regclass AND attnum>0 AND NOT attisdropped
                    AND has_column_privilege(attrelid,attnum,'UPDATE') <>
                        (attname IN ('metadata','attached','revision','lease_id','lease_until')))""").fetchone()
            if not access or not access[0]:
                raise ValueError()
    except (ValueError, psycopg.Error):
        raise RuntimeError("Database runtime authorization failed") from None


class Postgres:
    def __init__(self, dsn, *, hosted=False, local_smoke=False):
        self.recovery = Recovery()
        self.dsn = dsn
        self.pool = None
        if hosted:
            try:
                settings = psycopg.conninfo.conninfo_to_dict(dsn)
                if not settings.get("host") or not settings.get("dbname"):
                    raise ValueError()
                if local_smoke:
                    if settings["host"] != "127.0.0.1" or settings.get("hostaddr", "127.0.0.1") != "127.0.0.1":
                        raise ValueError()
                    options = dict(sslmode="require")
                else:
                    ca = Path(os.environ.get("BRIDGE_DB_CA_FILE", ""))
                    if (not ca.is_absolute() or not ca.is_file()
                            or settings.get("sslmode") != "verify-full"
                            or not re.fullmatch(r"bridge_app(?:[.][a-z0-9]+)?", settings.get("user", ""))
                            or not settings.get("password")
                            or not re.fullmatch(r"[a-zA-Z0-9.-]+", settings["host"])
                            or set(settings) - {"host", "port", "dbname", "user", "password", "sslmode"}):
                        raise ValueError()
                    options = dict(sslmode="verify-full", sslrootcert=str(ca), gssencmode="disable")
                self.pool = ConnectionPool(
                    dsn, min_size=0, max_size=4, max_waiting=16, timeout=10,
                    max_idle=60, max_lifetime=900, open=False,
                    configure=None if local_smoke else verify_runtime,
                    kwargs=dict(connect_timeout=6, prepare_threshold=None, **options))
            except (ValueError, OSError, psycopg.Error):
                raise RuntimeError("Invalid hosted database configuration") from None

    def start(self):
        if self.pool:
            self.pool.open()
            try:
                self.execute("SELECT revision FROM bridge_private.resources LIMIT 0", ())
            except Problem:
                self.pool.close()
                raise RuntimeError("Hosted storage unavailable or migration missing") from None

    def close(self):
        if self.pool:
            self.pool.close()

    @contextmanager
    def transaction(self):
        try:
            connection = self.pool.connection() if self.pool else psycopg.connect(
                self.dsn, connect_timeout=5, prepare_threshold=None, sslmode="require")
            with connection as db:
                with db.pipeline():
                    if self.pool:
                        db.execute("SET LOCAL ROLE bridge_runtime")
                    db.execute("SET LOCAL statement_timeout = '8s'")
                    db.execute("SET LOCAL lock_timeout = '3s'")
                    yield db
        except psycopg.Error:
            raise Problem(503, "Storage unavailable. Retry later.") from None

    def execute(self, statement, params):
        with self.transaction() as db:
            return db.execute(statement, params).fetchone()

    def put(self, kind, value):
        key = token_urlsafe(32)
        self.execute("""WITH cleanup AS (DELETE FROM bridge_private.resources
                          WHERE expires_at <= now())
                        INSERT INTO bridge_private.resources(kind,key_hash,payload)
                        VALUES (%s,%s,%s) RETURNING revision""",
                     (kind, digest(key), Jsonb(encode(kind, value))))
        return key

    def read(self, kind, key):
        row = self.execute("""SELECT payload,revision FROM bridge_private.resources
                              WHERE kind=%s AND key_hash=%s AND expires_at>now()""",
                           (kind, digest(key)))
        if row is None:
            raise Problem(404, "Missing or expired resource")
        return decode(kind, row[0]), row[1]

    def get(self, kind, key):
        return self.read(kind, key)[0]

    @contextmanager
    def edit(self, key):
        session, revision = self.read("session", key)
        with self.recovery.bind(key, revision):
            yield session
        saved = self.execute("""UPDATE bridge_private.resources
                                SET payload=%s,revision=revision+1
                                WHERE kind='session' AND key_hash=%s AND revision=%s
                                AND expires_at>now() RETURNING revision""",
                             (Jsonb(encode("session", session)), digest(key), revision))
        if saved is None:
            raise Problem(409, "Progress changed or expired. Restore before retrying.",
                          code="concurrent_request")

    def delete(self, kind, key):
        if kind == "session":
            self.recovery.discard(key)
        self.execute("""DELETE FROM bridge_private.resources
                        WHERE kind=%s AND key_hash=%s RETURNING revision""", (kind, digest(key)))


def configured_store():
    url = os.getenv("BRIDGE_RUNTIME_DB_URL")
    profile = os.getenv("BRIDGE_ENV", "development").strip().lower()
    if (profile not in {"development", "test", "staging", "production"}
            or any(k in os.environ for k in ("SUPABASE_DB_URL", "BRIDGE_MIGRATION_DB_URL",
                                             "BRIDGE_TEST_DB_URL", "NEXT_PUBLIC_BRIDGE_RUNTIME_DB_URL"))):
        raise RuntimeError("Invalid hosted database configuration")
    deployed = (profile in {"staging", "production"} or "RENDER" in os.environ
                or any(os.getenv(k, "").strip().lower() in {"production", "prod", "staging"}
                       for k in ("NODE_ENV", "APP_ENV", "ENVIRONMENT")))
    if url is None and not deployed:
        return Memory()
    token = os.getenv("BRIDGE_GATEWAY_TOKEN", "")
    if not url or len(token) < 32 or not token.isascii() or not token.isprintable() or token.strip() != token:
        raise RuntimeError("Invalid hosted database configuration")
    return Postgres(url, hosted=True)
