BEGIN;
CREATE TABLE bridge_private.workspaces (
    handle_hash char(64) PRIMARY KEY,
    material_hash char(64) UNIQUE NOT NULL,
    metadata jsonb NOT NULL CHECK (jsonb_typeof(metadata) = 'object'),
    attached boolean NOT NULL DEFAULT false,
    revision bigint NOT NULL DEFAULT 0,
    lease_id uuid,
    lease_until timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    CHECK ((lease_id IS NULL) = (lease_until IS NULL)),
    CHECK (expires_at <= created_at + interval '1 hour')
);
CREATE INDEX workspace_expiry ON bridge_private.workspaces(expires_at);
ALTER TABLE bridge_private.workspaces ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON bridge_private.workspaces FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, DELETE ON bridge_private.workspaces TO bridge_runtime;
GRANT UPDATE(metadata, attached, revision, lease_id, lease_until)
    ON bridge_private.workspaces TO bridge_runtime;
CREATE POLICY workspace_server ON bridge_private.workspaces
    FOR ALL TO bridge_runtime USING (true) WITH CHECK (true);
CREATE OR REPLACE FUNCTION bridge_private.purge_expired() RETURNS void
LANGUAGE sql SECURITY INVOKER SET search_path = '' AS $$
    DELETE FROM bridge_private.workspaces WHERE expires_at <= now();
    DELETE FROM bridge_private.resources WHERE expires_at <= now();
$$;
COMMIT;
