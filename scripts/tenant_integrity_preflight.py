"""Read-only preflight for NOVA tenant/workspace integrity.

Usage:
    DATABASE_URL='postgresql://...' python scripts/tenant_integrity_preflight.py

The script reports counts and numeric IDs only. It never changes data. Run against
a restored/staging database first; do not point it at production without approval.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any

from sqlalchemy import create_engine, inspect, text


RESOURCE_TABLES = (
    "copilot_sessions",
    "knowledge_collections",
    "documents",
    "resumes",
)

CHECKS: dict[str, str] = {
    "workspace_resource_owner_membership": """
        SELECT r.id
        FROM {table} AS r
        JOIN workspaces AS w ON w.id = r.workspace_id
        LEFT JOIN workspace_memberships AS wm
          ON wm.workspace_id = w.id AND wm.user_id = r.user_id AND wm.status = 'active'
        LEFT JOIN organization_memberships AS om
          ON om.organization_id = w.organization_id AND om.user_id = r.user_id AND om.status = 'active'
        WHERE r.workspace_id IS NOT NULL
          AND (wm.id IS NULL OR om.id IS NULL)
        ORDER BY r.id LIMIT 100
    """,
    "workspace_membership_without_active_org_membership": """
        SELECT wm.id
        FROM workspace_memberships AS wm
        JOIN workspaces AS w ON w.id = wm.workspace_id
        LEFT JOIN organization_memberships AS om
          ON om.organization_id = w.organization_id AND om.user_id = wm.user_id AND om.status = 'active'
        WHERE wm.status = 'active' AND om.id IS NULL
        ORDER BY wm.id LIMIT 100
    """,
    "document_share_recipient_membership": """
        SELECT s.id FROM document_shares AS s
        JOIN documents AS d ON d.id = s.document_id
        LEFT JOIN workspaces AS w ON w.id = d.workspace_id
        LEFT JOIN workspace_memberships AS wm
          ON wm.workspace_id = w.id AND wm.user_id = s.recipient_user_id AND wm.status = 'active'
        LEFT JOIN organization_memberships AS om
          ON om.organization_id = w.organization_id AND om.user_id = s.recipient_user_id AND om.status = 'active'
        WHERE d.workspace_id IS NULL OR wm.id IS NULL OR om.id IS NULL
        ORDER BY s.id LIMIT 100
    """,
    "resume_share_recipient_membership": """
        SELECT s.id FROM resume_shares AS s
        JOIN resumes AS r ON r.id = s.resume_id
        LEFT JOIN workspaces AS w ON w.id = r.workspace_id
        LEFT JOIN workspace_memberships AS wm
          ON wm.workspace_id = w.id AND wm.user_id = s.recipient_user_id AND wm.status = 'active'
        LEFT JOIN organization_memberships AS om
          ON om.organization_id = w.organization_id AND om.user_id = s.recipient_user_id AND om.status = 'active'
        WHERE r.workspace_id IS NULL OR wm.id IS NULL OR om.id IS NULL
        ORDER BY s.id LIMIT 100
    """,
    "session_share_recipient_membership": """
        SELECT s.id FROM session_member_shares AS s
        JOIN copilot_sessions AS cs ON cs.id = s.session_id
        LEFT JOIN workspaces AS w ON w.id = cs.workspace_id
        LEFT JOIN workspace_memberships AS wm
          ON wm.workspace_id = w.id AND wm.user_id = s.recipient_user_id AND wm.status = 'active'
        LEFT JOIN organization_memberships AS om
          ON om.organization_id = w.organization_id AND om.user_id = s.recipient_user_id AND om.status = 'active'
        WHERE cs.workspace_id IS NULL OR wm.id IS NULL OR om.id IS NULL
        ORDER BY s.id LIMIT 100
    """,
    "document_share_owner_mismatch": """
        SELECT s.id
        FROM document_shares AS s
        JOIN documents AS d ON d.id = s.document_id
        WHERE s.owner_user_id <> d.user_id
        ORDER BY s.id LIMIT 100
    """,
    "resume_share_owner_mismatch": """
        SELECT s.id
        FROM resume_shares AS s
        JOIN resumes AS r ON r.id = s.resume_id
        WHERE s.owner_user_id <> r.user_id
        ORDER BY s.id LIMIT 100
    """,
    "session_share_owner_mismatch": """
        SELECT s.id
        FROM session_member_shares AS s
        JOIN copilot_sessions AS cs ON cs.id = s.session_id
        WHERE s.owner_user_id <> cs.user_id
        ORDER BY s.id LIMIT 100
    """,
    "meeting_insight_owner_mismatch": """
        SELECT mi.id
        FROM meeting_insights AS mi
        JOIN copilot_sessions AS cs ON cs.id = mi.session_id
        WHERE mi.user_id <> cs.user_id
        ORDER BY mi.id LIMIT 100
    """,
    "meeting_action_owner_mismatch": """
        SELECT ma.id
        FROM meeting_action_items AS ma
        JOIN copilot_sessions AS cs ON cs.id = ma.session_id
        WHERE ma.user_id <> cs.user_id
        ORDER BY ma.id LIMIT 100
    """,
    "document_chunk_owner_mismatch": """
        SELECT c.id
        FROM document_chunks AS c
        JOIN documents AS d ON d.id = c.document_id
        WHERE c.user_id <> d.user_id
        ORDER BY c.id LIMIT 100
    """,
    "document_collection_owner_mismatch": """
        SELECT d.id
        FROM documents AS d
        LEFT JOIN knowledge_collections AS k
          ON k.id = d.collection_id AND k.user_id = d.user_id
        WHERE d.collection_id IS NOT NULL AND k.id IS NULL
        ORDER BY d.id LIMIT 100
    """,
}


def run_preflight(connection) -> dict[str, Any]:
    inspector = inspect(connection)
    tables = set(inspector.get_table_names())
    results: dict[str, Any] = {}

    for table in RESOURCE_TABLES:
        if table not in tables or not {"id", "user_id", "workspace_id"}.issubset(
            {column["name"] for column in inspector.get_columns(table)}
        ):
            results[f"workspace_resource_owner_membership:{table}"] = {
                "status": "skipped",
                "reason": "table or required columns are absent",
            }
            continue
        rows = connection.execute(
            text(CHECKS["workspace_resource_owner_membership"].format(table=table))
        ).scalars().all()
        results[f"workspace_resource_owner_membership:{table}"] = {
            "status": "fail" if rows else "pass",
            "count_at_least": len(rows),
            "sample_ids": rows[:20],
        }

    required_tables = {
        "workspace_membership_without_active_org_membership": {
            "workspace_memberships", "workspaces", "organization_memberships"
        },
        "document_share_owner_mismatch": {"document_shares", "documents"},
        "document_share_recipient_membership": {"document_shares", "documents", "workspaces", "workspace_memberships", "organization_memberships"},
        "resume_share_owner_mismatch": {"resume_shares", "resumes"},
        "resume_share_recipient_membership": {"resume_shares", "resumes", "workspaces", "workspace_memberships", "organization_memberships"},
        "session_share_owner_mismatch": {"session_member_shares", "copilot_sessions"},
        "session_share_recipient_membership": {"session_member_shares", "copilot_sessions", "workspaces", "workspace_memberships", "organization_memberships"},
        "meeting_insight_owner_mismatch": {"meeting_insights", "copilot_sessions"},
        "meeting_action_owner_mismatch": {"meeting_action_items", "copilot_sessions"},
        "document_chunk_owner_mismatch": {"document_chunks", "documents"},
        "document_collection_owner_mismatch": {"documents", "knowledge_collections"},
    }
    for name, required in required_tables.items():
        if not required.issubset(tables):
            results[name] = {
                "status": "skipped",
                "reason": "missing tables: " + ", ".join(sorted(required - tables)),
            }
            continue
        rows = connection.execute(text(CHECKS[name])).scalars().all()
        results[name] = {
            "status": "fail" if rows else "pass",
            "count_at_least": len(rows),
            "sample_ids": rows[:20],
        }

    return results


def main() -> int:
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        print("ERROR: DATABASE_URL is required.", file=sys.stderr)
        return 2

    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            if connection.dialect.name == "postgresql":
                connection.execute(text("SET TRANSACTION READ ONLY"))
            elif connection.dialect.name == "sqlite":
                connection.exec_driver_sql("PRAGMA query_only = ON")
            results = run_preflight(connection)
        print(json.dumps(results, indent=2, sort_keys=True))
        failed = [name for name, result in results.items() if result["status"] == "fail"]
        skipped = [name for name, result in results.items() if result["status"] == "skipped"]
        print(f"\nSummary: {len(failed)} failed, {len(skipped)} skipped, "
              f"{len(results) - len(failed) - len(skipped)} passed.")
        return 1 if failed else 0
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
