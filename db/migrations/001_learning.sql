BEGIN;
CREATE SCHEMA IF NOT EXISTS bridge_private;
REVOKE ALL ON SCHEMA bridge_private FROM PUBLIC;
CREATE TABLE IF NOT EXISTS bridge_private.resources (
    kind text NOT NULL CHECK (kind IN ('material','pair','session')),
    key_hash char(64) NOT NULL,
    revision bigint NOT NULL DEFAULT 0,
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL DEFAULT now() + interval '1 hour',
    PRIMARY KEY (kind, key_hash)
);
REVOKE ALL ON bridge_private.resources FROM PUBLIC;
ALTER TABLE bridge_private.resources ENABLE ROW LEVEL SECURITY;
CREATE INDEX IF NOT EXISTS resources_expiry ON bridge_private.resources(expires_at);
CREATE OR REPLACE FUNCTION bridge_private.purge_expired() RETURNS void
LANGUAGE sql SECURITY INVOKER SET search_path = '' AS $$
    DELETE FROM bridge_private.resources WHERE expires_at <= now();
$$;
REVOKE ALL ON FUNCTION bridge_private.purge_expired() FROM PUBLIC;
COMMIT;
