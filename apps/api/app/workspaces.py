"""Private browser workspaces. A derived key addresses each managed session."""
from copy import deepcopy
from contextlib import contextmanager
from dataclasses import dataclass
from secrets import token_hex
from time import monotonic
from uuid import uuid4

from psycopg.types.json import Jsonb

from .materials import Document, Problem
from .workflow import Session
from .storage import Memory, decode, digest, encode


@dataclass
class Pending:
    value: Document | Session
    page: int | None = None
    seen_signatures: list[str] | None = None
    seen_scenarios: list[str] | None = None

    def attach(
        self,
        session: Session,
        page: int,
        *,
        seen_signatures: list[str] | None = None,
        seen_scenarios: list[str] | None = None,
    ):
        if not isinstance(self.value, Document):
            conflict()
        self.value = session
        self.page = page
        self.seen_signatures = seen_signatures
        self.seen_scenarios = seen_scenarios

    def session(self):
        if not isinstance(self.value, Session):
            conflict()
        return self.value


def missing():
    raise Problem(404, "Missing or expired workspace")


def conflict():
    raise Problem(409, "Restore before retrying", code="concurrent_request")


def internal_key(handle):
    return "ws." + digest("session:" + handle)


def register(store, material, metadata, previous=None, revision=None):
    # Only this function can insert a mapping. Never accept a caller-chosen handle.
    handle = token_hex(32)
    key = internal_key(handle)
    if isinstance(store, Memory):
        with store.lock:
            until, _ = store.records.get(("material", material), (0, None))
            if until <= monotonic():
                missing()
            if ("workspace", key) in store.records:
                conflict()
            if previous is not None:
                expires, old = store.records.get(("workspace", previous), (0, None))
                if (expires <= monotonic() or old["revision"] != revision
                        or old["deadline"] > monotonic()):
                    conflict()
            store.records["workspace", key] = (until, dict(
                material=material, metadata=metadata, attached=False, revision=0,
                lease=None, deadline=0))
            if previous is not None:
                del store.records["workspace", previous]
    else:
        # Roll back both mappings on conflict, including a failed insert.
        with store.transaction() as db:
            if previous is not None:
                removed = db.execute("""DELETE FROM bridge_private.workspaces
                    WHERE handle_hash=%s AND revision=%s AND expires_at>clock_timestamp()
                    AND (lease_until IS NULL OR lease_until<=clock_timestamp())
                    RETURNING revision""", (digest(previous), revision)).fetchone()
                if not removed:
                    conflict()
            row = db.execute("""WITH expired AS (
                    DELETE FROM bridge_private.workspaces WHERE expires_at <= now())
                INSERT INTO bridge_private.workspaces(handle_hash,material_hash,metadata,expires_at)
                SELECT %s,key_hash,%s,expires_at FROM bridge_private.resources
                WHERE kind='material' AND key_hash=%s AND expires_at>clock_timestamp()
                ON CONFLICT DO NOTHING RETURNING revision""",
                (digest(key), Jsonb(metadata), digest(material))).fetchone()
            if row is None:
                conflict()
    if previous is not None:
        store.recovery.discard(previous)
    return handle


def local(store, key):
    until, w = store.records.get(("workspace", key), (0, None))
    if until <= monotonic() or ("material", w["material"]) not in store.records:
        missing()
    if w["attached"] and ("session", key) not in store.records:
        missing()
    return until, w


def lookup(store, key):
    if isinstance(store, Memory):
        with store.lock:
            _, w = local(store, key)
            return dict(**w["metadata"], attached=w["attached"],
                        busy=w["deadline"] > monotonic(), revision=w["revision"])
    row = store.execute("""SELECT w.metadata,w.attached,
            coalesce(w.lease_until>clock_timestamp(),false),w.revision
        FROM bridge_private.workspaces w
        JOIN bridge_private.resources m ON m.kind='material' AND m.key_hash=w.material_hash
        LEFT JOIN bridge_private.resources s ON s.kind='session' AND s.key_hash=w.handle_hash
        WHERE w.handle_hash=%s AND w.expires_at>clock_timestamp()
        AND m.expires_at>clock_timestamp() AND (NOT w.attached OR s.expires_at>clock_timestamp())""",
        (digest(key),))
    if not row:
        missing()
    return dict(**row[0], attached=row[1], busy=row[2], revision=row[3])


def remove(store, key, revision=None):
    store.recovery.discard(key)
    # Explicit deletion preempts any lease. Replacement must match the prior read.
    if isinstance(store, Memory):
        with store.lock:
            _, w = local(store, key)
            if revision is not None and (revision != w["revision"] or w["deadline"] > monotonic()):
                conflict()
            if revision is not None:
                del store.records["workspace", key]
                return
            for kind, token in (("workspace", key), ("session", key), ("material", w["material"])):
                store.records.pop((kind, token), None)
        return
    row = store.execute("""WITH gone AS (
        DELETE FROM bridge_private.workspaces WHERE handle_hash=%s
        AND (%s::bigint IS NULL OR (revision=%s AND
             (lease_until IS NULL OR lease_until<=clock_timestamp())))
        RETURNING material_hash,handle_hash), deleted AS (
        DELETE FROM bridge_private.resources r USING gone g
        WHERE %s::bigint IS NULL AND ((r.kind='session' AND r.key_hash=g.handle_hash)
           OR (r.kind='material' AND r.key_hash=g.material_hash)))
        SELECT 1 FROM gone""", (digest(key), revision, revision, revision))
    if not row:
        if revision is not None:
            conflict()
        missing()


@contextmanager
def lease(store, key, attaching=False, expected=None):
    """Yield a detached snapshot. Never hold a connection during generation."""
    owner = uuid4()
    kind = "material" if attaching else "session"
    if isinstance(store, Memory):
        with store.lock:
            until, w = local(store, key)
            if w["attached"] == attaching or w["deadline"] > monotonic():
                conflict()
            version = w["revision"]
            if expected is not None and version != expected:
                conflict()
            value = store.records[kind, w["material"] if attaching else key][1]
            if not attaching:
                value = decode(kind, deepcopy(encode(kind, value)))
            w.update(lease=owner, deadline=monotonic()+90)
        try:
            pending = Pending(value)
            with store.recovery.bind(key, (version, w["material"])):
                yield pending
            with store.lock:
                _, current = local(store, key)
                if (current["lease"] != owner or current["revision"] != version
                        or current["deadline"] <= monotonic()):
                    conflict()
                session = pending.session()
                if attaching:
                    current["metadata"]["page"] = pending.page
                    if pending.seen_signatures is not None:
                        current["metadata"]["seen_signatures"] = list(pending.seen_signatures[-16:])
                    if pending.seen_scenarios is not None:
                        current["metadata"]["seen_scenarios"] = list(pending.seen_scenarios[-16:])
                else:
                    if getattr(session, "seen_signatures", None):
                        current["metadata"]["seen_signatures"] = list(session.seen_signatures[-16:])
                    if getattr(session, "seen_scenarios", None):
                        current["metadata"]["seen_scenarios"] = list(session.seen_scenarios[-16:])
                store.records["session", key] = (until, session)
                current.update(attached=True, revision=version+1)
        finally:
            with store.lock:
                if w["lease"] == owner:
                    w.update(lease=None, deadline=0)
        return

    h = digest(key)
    row = store.execute("""UPDATE bridge_private.workspaces SET lease_id=%s,
        lease_until=least(expires_at,clock_timestamp()+interval '90 seconds')
        WHERE handle_hash=%s AND attached=%s AND expires_at>clock_timestamp()
        AND (%s::bigint IS NULL OR revision=%s)
        AND (lease_until IS NULL OR lease_until<=clock_timestamp())
        RETURNING revision,material_hash""", (owner, h, not attaching, expected, expected))
    if not row:
        lookup(store, key)
        conflict()
    version, material = row
    committed = False
    try:
        resource = store.execute("""SELECT payload,revision FROM bridge_private.resources
            WHERE kind=%s AND key_hash=%s AND expires_at>clock_timestamp()""",
            (kind, material if attaching else h))
        if not resource:
            missing()
        pending = Pending(decode(kind, resource[0]))
        with store.recovery.bind(key, (version, resource[1], material)):
            yield pending
        with store.transaction() as db:
            # Lock and recheck after inference. A stale owner cannot release a newer lease.
            guard = db.execute("""SELECT expires_at FROM bridge_private.workspaces
                WHERE handle_hash=%s AND revision=%s AND lease_id=%s
                AND lease_until>clock_timestamp() AND expires_at>clock_timestamp()
                FOR UPDATE""", (h, version, owner)).fetchone()
            if not guard:
                conflict()
            payload = Jsonb(encode("session", pending.session()))
            if attaching:
                saved = db.execute("""INSERT INTO bridge_private.resources
                    (kind,key_hash,payload,expires_at,revision)
                    SELECT 'session',%s,%s,%s,1 WHERE %s>clock_timestamp()
                    ON CONFLICT DO NOTHING RETURNING revision""", (h, payload, guard[0], guard[0]))
            else:
                saved = db.execute("""UPDATE bridge_private.resources SET payload=%s,
                    revision=revision+1 WHERE kind='session' AND key_hash=%s
                    AND revision=%s AND expires_at>clock_timestamp() RETURNING revision""",
                    (payload, h, resource[1]))
            if not saved.fetchone():
                conflict()
            meta_patch = {}
            session = pending.session()
            if attaching:
                meta_patch["page"] = pending.page
                if pending.seen_signatures is not None:
                    meta_patch["seen_signatures"] = list(pending.seen_signatures[-16:])
                if pending.seen_scenarios is not None:
                    meta_patch["seen_scenarios"] = list(pending.seen_scenarios[-16:])
            else:
                if getattr(session, "seen_signatures", None):
                    meta_patch["seen_signatures"] = list(session.seen_signatures[-16:])
                if getattr(session, "seen_scenarios", None):
                    meta_patch["seen_scenarios"] = list(session.seen_scenarios[-16:])
            # Recheck the deadline after any resource lock wait. Roll back both writes on loss.
            updated = db.execute("""UPDATE bridge_private.workspaces SET attached=true,
                metadata=metadata || %s,revision=revision+1,lease_id=NULL,lease_until=NULL
                WHERE handle_hash=%s AND revision=%s AND lease_id=%s
                AND lease_until>clock_timestamp() AND expires_at>clock_timestamp()
                AND EXISTS (SELECT 1 FROM bridge_private.resources WHERE kind='material'
                    AND key_hash=%s AND expires_at>clock_timestamp())
                RETURNING revision""",
                (Jsonb(meta_patch), h, version, owner, material))
            if not updated.fetchone():
                conflict()
        committed = True
    finally:
        if not committed:
            store.execute("""UPDATE bridge_private.workspaces SET lease_id=NULL,lease_until=NULL
                WHERE handle_hash=%s AND lease_id=%s RETURNING revision""", (h, owner))
