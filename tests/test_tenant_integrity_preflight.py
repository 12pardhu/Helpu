from sqlalchemy import create_engine, text

from scripts.tenant_integrity_preflight import run_preflight


def test_tenant_integrity_preflight_detects_owner_and_membership_mismatches():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE workspaces (id INTEGER PRIMARY KEY, organization_id INTEGER)"))
        connection.execute(text("CREATE TABLE workspace_memberships (id INTEGER PRIMARY KEY, workspace_id INTEGER, user_id INTEGER, status TEXT)"))
        connection.execute(text("CREATE TABLE organization_memberships (id INTEGER PRIMARY KEY, organization_id INTEGER, user_id INTEGER, status TEXT)"))
        for table in ("copilot_sessions", "knowledge_collections", "documents", "resumes"):
            connection.execute(text(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY, user_id INTEGER, workspace_id INTEGER, collection_id INTEGER)")) if table == "documents" else connection.execute(text(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY, user_id INTEGER, workspace_id INTEGER)"))
        connection.execute(text("CREATE TABLE document_shares (id INTEGER PRIMARY KEY, document_id INTEGER, owner_user_id INTEGER, recipient_user_id INTEGER)"))
        connection.execute(text("CREATE TABLE resume_shares (id INTEGER PRIMARY KEY, resume_id INTEGER, owner_user_id INTEGER, recipient_user_id INTEGER)"))
        connection.execute(text("CREATE TABLE session_member_shares (id INTEGER PRIMARY KEY, session_id INTEGER, owner_user_id INTEGER, recipient_user_id INTEGER)"))
        connection.execute(text("CREATE TABLE meeting_insights (id INTEGER PRIMARY KEY, session_id INTEGER, user_id INTEGER)"))
        connection.execute(text("CREATE TABLE meeting_action_items (id INTEGER PRIMARY KEY, session_id INTEGER, user_id INTEGER)"))
        connection.execute(text("CREATE TABLE document_chunks (id INTEGER PRIMARY KEY, document_id INTEGER, user_id INTEGER)"))

        connection.execute(text("INSERT INTO workspaces VALUES (10, 100)"))
        connection.execute(text("INSERT INTO workspace_memberships VALUES (1, 10, 1, 'active')"))
        connection.execute(text("INSERT INTO organization_memberships VALUES (1, 100, 1, 'active')"))
        connection.execute(text("INSERT INTO copilot_sessions VALUES (1, 1, 10)"))
        connection.execute(text("INSERT INTO knowledge_collections VALUES (1, 1, 10)"))
        connection.execute(text("INSERT INTO knowledge_collections VALUES (2, 2, 10)"))
        connection.execute(text("INSERT INTO documents VALUES (1, 1, 10, 2)"))
        connection.execute(text("INSERT INTO document_chunks VALUES (1, 1, 2)"))
        connection.execute(text("INSERT INTO resumes VALUES (1, 1, 10)"))

        # Deliberately inconsistent share and child ownership rows.
        connection.execute(text("INSERT INTO document_shares VALUES (1, 1, 2, 3)"))
        connection.execute(text("INSERT INTO resume_shares VALUES (1, 1, 2, 3)"))
        connection.execute(text("INSERT INTO session_member_shares VALUES (1, 1, 2, 3)"))
        connection.execute(text("INSERT INTO meeting_insights VALUES (1, 1, 2)"))
        connection.execute(text("INSERT INTO meeting_action_items VALUES (1, 1, 2)"))

        results = run_preflight(connection)

    assert results["workspace_resource_owner_membership:copilot_sessions"]["status"] == "pass"
    assert results["workspace_resource_owner_membership:documents"]["status"] == "pass"
    assert results["document_share_owner_mismatch"]["status"] == "fail"
    assert results["document_share_recipient_membership"]["status"] == "fail"
    assert results["resume_share_owner_mismatch"]["status"] == "fail"
    assert results["resume_share_recipient_membership"]["status"] == "fail"
    assert results["session_share_owner_mismatch"]["status"] == "fail"
    assert results["session_share_recipient_membership"]["status"] == "fail"
    assert results["meeting_insight_owner_mismatch"]["status"] == "fail"
    assert results["meeting_action_owner_mismatch"]["status"] == "fail"
    assert results["document_chunk_owner_mismatch"]["status"] == "fail"
    assert results["document_collection_owner_mismatch"]["status"] == "fail"


def test_tenant_integrity_preflight_skips_absent_optional_tables():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY)"))
        results = run_preflight(connection)

    assert results["document_share_owner_mismatch"]["status"] == "skipped"
    assert results["document_chunk_owner_mismatch"]["status"] == "skipped"
    assert results["document_collection_owner_mismatch"]["status"] == "skipped"
    assert results["workspace_resource_owner_membership:documents"]["status"] == "skipped"
