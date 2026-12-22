-- Apply once, in the same transaction as initial provisioning or after 001.
-- A pre-existing role is a conflict. Never adopt another application's role.
BEGIN;
CREATE ROLE bridge_runtime NOLOGIN NOBYPASSRLS;
GRANT bridge_runtime TO CURRENT_USER;
REVOKE ALL ON SCHEMA bridge_private FROM anon, authenticated;
REVOKE ALL ON bridge_private.resources FROM anon, authenticated;
REVOKE ALL ON FUNCTION bridge_private.purge_expired() FROM anon, authenticated;
GRANT USAGE ON SCHEMA bridge_private TO bridge_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON bridge_private.resources TO bridge_runtime;
CREATE POLICY bridge_server ON bridge_private.resources
    FOR ALL TO bridge_runtime USING (true) WITH CHECK (true);
COMMIT;
