"""Local-only policy for the two standalone QA launchers."""
import os

from fastapi import HTTPException, Request


def safe_environment():
    return (os.getenv("BRIDGE_ENV", "development").strip().lower() in {"development", "test"}
            and not any(k in os.environ for k in (
                "RENDER", "BRIDGE_RUNTIME_DB_URL", "SUPABASE_DB_URL", "BRIDGE_MIGRATION_DB_URL",
                "BRIDGE_TEST_DB_URL", "NEXT_PUBLIC_BRIDGE_RUNTIME_DB_URL"))
            and not any(os.getenv(k, "").strip().lower() in {"production", "prod", "staging"}
                        for k in ("NODE_ENV", "APP_ENV", "ENVIRONMENT")))


def require_local_qa(request: Request):
    if not safe_environment():
        raise HTTPException(404)
    if not request.client or request.client.host not in ("127.0.0.1", "::1"):
        raise HTTPException(403)
