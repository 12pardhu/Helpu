import asyncio
import uuid
import httpx

from helpu import app, rate_limit_store


async def req(method, path, **kwargs):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, **kwargs)


def auth():
    # Each integration-test account starts with a clean in-memory limiter bucket.
    # The suite intentionally reuses one ASGI client IP across hundreds of requests.
    if hasattr(rate_limit_store, "clear"):
        rate_limit_store.clear()
    email = f"phase10-{uuid.uuid4().hex}@example.com"
    created = asyncio.run(req("POST", "/api/v1/auth/register", json={
        "email": email, "full_name": "Phase Ten QA", "password": "correct-horse-battery"
    }))
    assert created.status_code == 201
    return {"Authorization": "Bearer " + created.json()["access_token"]}, email


def create_team(owner):
    response = asyncio.run(req("POST", "/api/v1/teams", headers=owner, json={"name": "Phase Ten Team"}))
    assert response.status_code == 201
    return response.json()["id"]


def invite_member(owner, team_id, member, email, role="member"):
    invite = asyncio.run(req("POST", f"/api/v1/teams/{team_id}/invites", headers=owner, json={"email": email, "role": role}))
    assert invite.status_code == 201
    accepted = asyncio.run(req("POST", "/api/v1/teams/invites/accept", headers=member, json={"token": invite.json()["token"]}))
    assert accepted.status_code == 200


def test_team_shared_document_is_visible_to_members_but_not_added_to_personal_library():
    owner, _ = auth()
    member, email = auth()
    team_id = create_team(owner)
    invite_member(owner, team_id, member, email)
    uploaded = asyncio.run(req("POST", "/api/v1/documents", headers=owner, files={"file": ("team-notes.txt", b"Private team engineering notes", "text/plain")}))
    assert uploaded.status_code == 201
    shared = asyncio.run(req("POST", f"/api/v1/teams/{team_id}/documents/{uploaded.json()['id']}/share", headers=owner))
    assert shared.status_code == 201
    visible = asyncio.run(req("GET", f"/api/v1/teams/{team_id}/documents", headers=member))
    personal = asyncio.run(req("GET", "/api/v1/documents", headers=member))
    assert any(item["id"] == uploaded.json()["id"] for item in visible.json())
    assert all(item["id"] != uploaded.json()["id"] for item in personal.json())


def test_team_session_collaboration_persists_events_and_enforces_viewer_role():
    owner, _ = auth()
    editor, editor_email = auth()
    viewer, viewer_email = auth()
    team_id = create_team(owner)
    invite_member(owner, team_id, editor, editor_email, "member")
    invite_member(owner, team_id, viewer, viewer_email, "viewer")
    session = asyncio.run(req("POST", "/api/v1/sessions", headers=owner, json={"title": "Shared interview", "session_type": "interview"}))
    session_id = session.json()["id"]
    shared = asyncio.run(req("POST", f"/api/v1/teams/{team_id}/sessions/{session_id}/share?role=editor", headers=owner))
    assert shared.status_code == 201
    snapshot = asyncio.run(req("GET", f"/api/v1/teams/{team_id}/sessions/{session_id}", headers=editor))
    assert snapshot.status_code == 200 and snapshot.json()["role"] == "editor"
    posted = asyncio.run(req("POST", f"/api/v1/teams/{team_id}/sessions/{session_id}/events", headers=editor, json={"event_type": "message", "content": "Let's review the system design."}))
    assert posted.status_code == 201
    viewer_denied = asyncio.run(req("POST", f"/api/v1/teams/{team_id}/sessions/{session_id}/events", headers=viewer, json={"event_type": "message", "content": "Viewer must not edit."}))
    assert viewer_denied.status_code == 403
    events = asyncio.run(req("GET", f"/api/v1/teams/{team_id}/sessions/{session_id}/events", headers=owner))
    assert events.status_code == 200
    assert events.json()[0]["payload"]["content"] == "Let's review the system design."
    assert asyncio.run(req("POST", f"/api/v1/teams/{team_id}/sessions/{session_id}/share?role=viewer", headers=owner)).status_code == 201
    denied = asyncio.run(req("POST", f"/api/v1/teams/{team_id}/sessions/{session_id}/events", headers=viewer, json={"content": "I should not be able to edit."}))
    assert denied.status_code == 403


def test_team_document_sharing_requires_admin_and_owner_of_document():
    owner, _ = auth()
    member, member_email = auth()
    outsider, _ = auth()
    team_id = create_team(owner)
    invite_member(owner, team_id, member, member_email)
    uploaded = asyncio.run(req("POST", "/api/v1/documents", headers=outsider, files={"file": ("private.txt", b"not shared", "text/plain")}))
    denied = asyncio.run(req("POST", f"/api/v1/teams/{team_id}/documents/{uploaded.json()['id']}/share", headers=owner))
    assert denied.status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/teams/{team_id}/documents", headers=outsider)).status_code == 404


def test_team_resource_shares_can_be_revoked():
    owner, _ = auth()
    member, email = auth()
    team_id = create_team(owner)
    invite_member(owner, team_id, member, email)
    uploaded = asyncio.run(req("POST", "/api/v1/documents", headers=owner, files={"file": ("revoke.txt", b"Shared until revoked", "text/plain")}))
    document_id = uploaded.json()["id"]
    assert asyncio.run(req("POST", f"/api/v1/teams/{team_id}/documents/{document_id}/share", headers=owner)).status_code == 201
    assert asyncio.run(req("DELETE", f"/api/v1/teams/{team_id}/documents/{document_id}/share", headers=owner)).status_code == 204
    docs = asyncio.run(req("GET", f"/api/v1/teams/{team_id}/documents", headers=member))
    assert all(item["id"] != document_id for item in docs.json())
    session_id = asyncio.run(req("POST", "/api/v1/sessions", headers=owner, json={"title": "Revocable", "session_type": "interview"})).json()["id"]
    assert asyncio.run(req("POST", f"/api/v1/teams/{team_id}/sessions/{session_id}/share?role=viewer", headers=owner)).status_code == 201
    assert asyncio.run(req("DELETE", f"/api/v1/teams/{team_id}/sessions/{session_id}/share", headers=owner)).status_code == 204
    assert asyncio.run(req("GET", f"/api/v1/teams/{team_id}/sessions/{session_id}", headers=member)).status_code == 404



def test_team_audit_log_records_sharing_and_is_admin_only():
    owner, _ = auth()
    member, member_email = auth()
    team_id = create_team(owner)
    invite_member(owner, team_id, member, member_email)
    uploaded = asyncio.run(req("POST", "/api/v1/documents", headers=owner, files={"file": ("audit.txt", b"Audit test notes", "text/plain")}))
    document_id = uploaded.json()["id"]
    shared = asyncio.run(req("POST", f"/api/v1/teams/{team_id}/documents/{document_id}/share", headers=owner))
    assert shared.status_code == 201
    owner_log = asyncio.run(req("GET", f"/api/v1/teams/{team_id}/audit", headers=owner))
    member_log = asyncio.run(req("GET", f"/api/v1/teams/{team_id}/audit", headers=member))
    assert owner_log.status_code == 200
    assert any(row["action"] == "document.shared" and row["resource_id"] == str(document_id) for row in owner_log.json())
    assert member_log.status_code == 403


def test_transcription_websocket_rejects_revoked_token_version():
    from fastapi.testclient import TestClient
    from helpu import SessionDB, User

    headers, email = auth()
    raw_token = headers["Authorization"].split(" ", 1)[1]
    with SessionDB() as session:
        user = session.query(User).filter(User.email == email).first()
        assert user is not None
        user.token_version = int(user.token_version or 0) + 1
        session.commit()

    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/ws/transcription") as websocket:
            websocket.send_json({"token": raw_token})
            message = websocket.receive_json()
            assert message["type"] == "error"
            assert message["message"] == "Authentication failed"


def test_organization_workspace_membership_and_resource_scope():
    from helpu import SessionDB, CopilotSession

    owner, _ = auth()
    member, member_email = auth()
    outsider, _ = auth()

    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA QA Organization"}))
    assert created.status_code == 201
    organization_id = created.json()["id"]
    workspace = created.json()["default_workspace"]
    workspace_id = workspace["id"]

    owner_workspaces = asyncio.run(req("GET", f"/api/v1/workspaces?organization_id={organization_id}", headers=owner))
    assert owner_workspaces.status_code == 200
    assert any(row["id"] == workspace_id for row in owner_workspaces.json())

    added = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": member_email, "role": "member"}))
    assert added.status_code == 201
    member_workspaces = asyncio.run(req("GET", f"/api/v1/workspaces?organization_id={organization_id}", headers=member))
    assert member_workspaces.status_code == 200
    assert any(row["id"] == workspace_id for row in member_workspaces.json())

    created_session = asyncio.run(req("POST", "/api/v1/sessions", headers=member, json={"title": "Workspace scoped session", "session_type": "general", "workspace_id": workspace_id}))
    assert created_session.status_code == 201
    with SessionDB() as session:
        stored = session.get(CopilotSession, created_session.json()["id"])
        assert stored is not None and stored.workspace_id == workspace_id

    denied = asyncio.run(req("POST", "/api/v1/sessions", headers=outsider, json={"title": "Should be denied", "session_type": "general", "workspace_id": workspace_id}))
    assert denied.status_code == 404

    outsider_list = asyncio.run(req("GET", f"/api/v1/workspaces?organization_id={organization_id}", headers=outsider))
    assert outsider_list.status_code == 200
    assert all(row["id"] != workspace_id for row in outsider_list.json())


def test_personal_workspace_is_created_and_workspace_membership_is_enforced():
    from helpu import SessionDB, User, Organization, Workspace, OrganizationMembership, WorkspaceMembership

    owner, owner_email = auth()
    outsider, _ = auth()
    owner_id = None
    with SessionDB() as session:
        owner_user = session.query(User).filter(User.email == owner_email).first()
        owner_id = owner_user.id
        personal = session.query(Workspace).join(Organization, Workspace.organization_id == Organization.id).filter(Organization.created_by_user_id == owner_id, Workspace.kind == "personal").first()
        assert personal is not None
        assert session.query(OrganizationMembership).filter_by(organization_id=personal.organization_id, user_id=owner_id, role="owner", status="active").first()
        assert session.query(WorkspaceMembership).filter_by(workspace_id=personal.id, user_id=owner_id, role="owner", status="active").first()

    owner_workspaces = asyncio.run(req("GET", "/api/v1/workspaces", headers=owner))
    outsider_workspaces = asyncio.run(req("GET", "/api/v1/workspaces", headers=outsider))
    assert owner_workspaces.status_code == 200 and len(owner_workspaces.json()) >= 1
    assert outsider_workspaces.status_code == 200
    assert all(row["id"] != owner_workspaces.json()[0]["id"] for row in outsider_workspaces.json())


def test_workspace_readding_member_reactivates_organization_membership_and_routes_are_unique():
    from helpu import SessionDB, OrganizationMembership, User

    owner, _ = auth()
    member, member_email = auth()
    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Reactivation QA"}))
    workspace_id = created.json()["default_workspace"]["id"]
    organization_id = created.json()["id"]

    first_add = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": member_email, "role": "member"}))
    assert first_add.status_code == 201
    with SessionDB() as session:
        member_user = session.query(User).filter_by(email=member_email).first()
        membership = session.query(OrganizationMembership).filter_by(organization_id=organization_id, user_id=member_user.id).first()
        assert membership is not None
        membership.status = "suspended"
        session.commit()

    assert asyncio.run(req("GET", f"/api/v1/workspaces?organization_id={organization_id}", headers=member)).json() == []
    readded = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": member_email, "role": "viewer"}))
    assert readded.status_code == 201
    visible = asyncio.run(req("GET", f"/api/v1/workspaces?organization_id={organization_id}", headers=member))
    assert visible.status_code == 200 and any(row["id"] == workspace_id for row in visible.json())

    route_keys = [(route.path, tuple(sorted(route.methods or ()))) for route in app.routes if hasattr(route, "path") and hasattr(route, "methods")]
    assert len(route_keys) == len(set(route_keys)), "Duplicate HTTP method + route path registration detected"
    assert ("/api/v1/organizations", ("GET",)) in route_keys
    assert ("/api/v1/organizations", ("POST",)) in route_keys
    assert ("/api/v1/workspaces", ("GET",)) in route_keys
    assert ("/api/v1/workspaces/{workspace_id}/members", ("POST",)) in route_keys

def test_workspace_invite_lifecycle_email_binding_acceptance_and_replay_protection():
    from helpu import SessionDB, WorkspaceInvite, WorkspaceMembership, User

    owner, _ = auth()
    invited, invited_email = auth()
    wrong_user, _ = auth()
    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Invite Lifecycle QA"}))
    workspace_id = created.json()["default_workspace"]["id"]

    issued = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/invites", headers=owner, json={"email": invited_email, "role": "viewer"}))
    assert issued.status_code == 201
    payload = issued.json()
    assert payload["email"] == invited_email
    assert payload["role"] == "viewer"
    assert payload["token"]

    pending = asyncio.run(req("GET", f"/api/v1/workspaces/{workspace_id}/invites", headers=owner))
    assert pending.status_code == 200 and any(row["id"] == payload["id"] for row in pending.json())

    wrong = asyncio.run(req("POST", "/api/v1/workspace-invites/accept", headers=wrong_user, json={"token": payload["token"]}))
    assert wrong.status_code == 403

    accepted = asyncio.run(req("POST", "/api/v1/workspace-invites/accept", headers=invited, json={"token": payload["token"]}))
    assert accepted.status_code == 200
    assert accepted.json()["role"] == "viewer"
    viewer_session = asyncio.run(req("POST", "/api/v1/sessions", headers=invited, json={"title": "Viewer write denied", "session_type": "general", "workspace_id": workspace_id}))
    assert viewer_session.status_code == 403
    viewer_collection = asyncio.run(req("POST", "/api/v1/collections", headers=invited, json={"name": "Viewer collection", "workspace_id": workspace_id}))
    assert viewer_collection.status_code == 403
    with SessionDB() as session:
        invited_user = session.query(User).filter_by(email=invited_email).first()
        membership = session.query(WorkspaceMembership).filter_by(workspace_id=workspace_id, user_id=invited_user.id).first()
        assert membership is not None and membership.role == "viewer" and membership.status == "active"
        invite = session.get(WorkspaceInvite, payload["id"])
        assert invite is not None and invite.accepted_at is not None

    replay = asyncio.run(req("POST", "/api/v1/workspace-invites/accept", headers=invited, json={"token": payload["token"]}))
    assert replay.status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/workspaces?organization_id={created.json()['id']}", headers=invited)).status_code == 200


def test_workspace_invite_revocation_and_expiry_are_enforced():
    from datetime import datetime, timezone, timedelta
    from helpu import SessionDB, WorkspaceInvite

    owner, _ = auth()
    member, member_email = auth()
    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Invite Revocation QA"}))
    workspace_id = created.json()["default_workspace"]["id"]

    issued = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/invites", headers=owner, json={"email": member_email, "role": "member"}))
    invite_id = issued.json()["id"]
    revoked = asyncio.run(req("DELETE", f"/api/v1/workspaces/{workspace_id}/invites/{invite_id}", headers=owner))
    assert revoked.status_code == 204
    denied = asyncio.run(req("POST", "/api/v1/workspace-invites/accept", headers=member, json={"token": issued.json()["token"]}))
    assert denied.status_code == 404

    issued2 = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/invites", headers=owner, json={"email": member_email, "role": "member"}))
    with SessionDB() as session:
        row = session.get(WorkspaceInvite, issued2.json()["id"])
        row.expires = datetime.now(timezone.utc) - timedelta(minutes=1)
        session.commit()
    expired = asyncio.run(req("POST", "/api/v1/workspace-invites/accept", headers=member, json={"token": issued2.json()["token"]}))
    assert expired.status_code == 410



def test_workspace_member_admin_controls_and_audit_history():
    from helpu import SessionDB, User, WorkspaceMembership

    owner, owner_email = auth()
    member, member_email = auth()
    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Member Admin QA"}))
    workspace_id = created.json()["default_workspace"]["id"]
    added = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": member_email, "role": "member"}))
    assert added.status_code == 201

    members = asyncio.run(req("GET", f"/api/v1/workspaces/{workspace_id}/members", headers=owner))
    assert members.status_code == 200
    member_row = next(row for row in members.json() if row["email"] == member_email)
    assert member_row["role"] == "member" and member_row["status"] == "active"

    changed = asyncio.run(req("PATCH", f"/api/v1/workspaces/{workspace_id}/members/{member_row['user_id']}", headers=owner, json={"role": "viewer"}))
    assert changed.status_code == 200 and changed.json()["role"] == "viewer"
    suspended = asyncio.run(req("DELETE", f"/api/v1/workspaces/{workspace_id}/members/{member_row['user_id']}", headers=owner))
    assert suspended.status_code == 204
    assert asyncio.run(req("GET", f"/api/v1/workspaces?organization_id={created.json()['id']}", headers=member)).json() == []

    audit = asyncio.run(req("GET", f"/api/v1/workspaces/{workspace_id}/audit", headers=owner))
    assert audit.status_code == 200
    actions = [row["action"] for row in audit.json()]
    assert "member.added" in actions and "member.updated" in actions and "member.suspended" in actions

    with SessionDB() as session:
        member_user = session.query(User).filter_by(email=member_email).first()
        membership = session.query(WorkspaceMembership).filter_by(workspace_id=workspace_id, user_id=member_user.id).first()
        assert membership.status == "suspended"


def test_workspace_member_admin_cannot_change_owner_or_self_suspend():
    from helpu import SessionDB, User, WorkspaceMembership

    owner, owner_email = auth()
    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Owner Guard QA"}))
    workspace_id = created.json()["default_workspace"]["id"]
    with SessionDB() as session:
        owner_user = session.query(User).filter_by(email=owner_email).first()
        owner_membership = session.query(WorkspaceMembership).filter_by(workspace_id=workspace_id, user_id=owner_user.id).first()
        assert owner_membership.role == "owner"

    changed = asyncio.run(req("PATCH", f"/api/v1/workspaces/{workspace_id}/members/{owner_user.id}", headers=owner, json={"role": "viewer"}))
    assert changed.status_code == 409
    self_suspend = asyncio.run(req("DELETE", f"/api/v1/workspaces/{workspace_id}/members/{owner_user.id}", headers=owner))
    assert self_suspend.status_code == 409


def test_workspace_membership_does_not_grant_implicit_access_to_other_users_resources():
    from helpu import SessionDB, CopilotSession, Document, Resume, KnowledgeCollection, User

    owner, owner_email = auth()
    member, member_email = auth()
    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Resource Isolation QA"}))
    workspace_id = created.json()["default_workspace"]["id"]
    added = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": member_email, "role": "member"}))
    assert added.status_code == 201

    with SessionDB() as session:
        owner_user = session.query(User).filter_by(email=owner_email).first()
        assert owner_user is not None
        owner_id = owner_user.id
        collection = KnowledgeCollection(user_id=owner_id, workspace_id=workspace_id, name="Private collection", description="")
        session.add(collection)
        session.flush()
        doc = Document(user_id=owner_id, workspace_id=workspace_id, collection_id=collection.id, filename="private.txt", content="private workspace document")
        resume = Resume(user_id=owner_id, workspace_id=workspace_id, filename="private-resume.txt", content="private resume", extracted="{}")
        meeting = CopilotSession(user_id=owner_id, workspace_id=workspace_id, title="Private meeting", kind="meeting")
        session.add_all([doc, resume, meeting])
        session.commit()
        doc_id, resume_id, session_id = doc.id, resume.id, meeting.id

    assert asyncio.run(req("GET", f"/api/v1/sessions?workspace_id={workspace_id}", headers=member)).json() == []
    assert asyncio.run(req("GET", f"/api/v1/documents?workspace_id={workspace_id}", headers=member)).json() == []
    assert asyncio.run(req("GET", f"/api/v1/resumes?workspace_id={workspace_id}", headers=member)).json() == []
    assert asyncio.run(req("GET", f"/api/v1/collections?workspace_id={workspace_id}", headers=member)).json() == []
    assert asyncio.run(req("GET", f"/api/v1/sessions/{session_id}", headers=member)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/resumes/{resume_id}", headers=member)).status_code == 404
    assert asyncio.run(req("PATCH", f"/api/v1/documents/{doc_id}", headers=member, json={"collection_id": None})).status_code == 404


def test_document_shares_are_explicit_read_only_and_revocable():
    from helpu import SessionDB, Document, User, Workspace

    owner, owner_email = auth()
    member, member_email = auth()
    outsider, _ = auth()
    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Document Sharing QA"}))
    workspace_id = created.json()["default_workspace"]["id"]
    added = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": member_email, "role": "member"}))
    assert added.status_code == 201

    with SessionDB() as session:
        owner_user = session.query(User).filter_by(email=owner_email).first()
        doc = Document(user_id=owner_user.id, workspace_id=workspace_id, filename="shared-brief.txt", content="Confidential project brief.")
        session.add(doc)
        session.commit()
        document_id = doc.id
        recipient = session.query(User).filter_by(email=member_email).first()
        recipient_id = recipient.id

    # Workspace membership alone does not expose the document.
    assert asyncio.run(req("GET", f"/api/v1/shared/documents/{document_id}", headers=member)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/shared/documents/{document_id}", headers=outsider)).status_code == 404

    shared = asyncio.run(req("POST", f"/api/v1/documents/{document_id}/shares", headers=owner, json={"recipient_user_id": recipient_id, "permission": "viewer"}))
    assert shared.status_code == 201
    assert shared.json()["permission"] == "viewer"

    read = asyncio.run(req("GET", f"/api/v1/shared/documents/{document_id}", headers=member))
    assert read.status_code == 200
    assert read.json()["content"] == "Confidential project brief."
    assert read.json()["read_only"] is True
    assert asyncio.run(req("GET", f"/api/v1/shared/documents/{document_id}", headers=outsider)).status_code == 404

    listed = asyncio.run(req("GET", "/api/v1/shared/documents", headers=member))
    assert any(item["id"] == document_id for item in listed.json())

    revoked = asyncio.run(req("DELETE", f"/api/v1/documents/{document_id}/shares/{shared.json()['id']}", headers=owner))
    assert revoked.status_code == 204
    assert asyncio.run(req("GET", f"/api/v1/shared/documents/{document_id}", headers=member)).status_code == 404

def test_ai_retrieval_honors_explicit_document_shares_and_revocation():
    from helpu import SessionDB, Document, User, ai_accessible_documents

    owner, owner_email = auth()
    member, member_email = auth()
    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA AI Share Retrieval QA"}))
    workspace_id = created.json()["default_workspace"]["id"]
    added = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": member_email, "role": "member"}))
    assert added.status_code == 201

    with SessionDB() as session:
        owner_user = session.query(User).filter_by(email=owner_email).first()
        recipient = session.query(User).filter_by(email=member_email).first()
        doc = Document(user_id=owner_user.id, workspace_id=workspace_id, filename="ai-shared.txt", content="NOVA retrieval access control.")
        session.add(doc)
        session.commit()
        document_id = doc.id
        recipient_id = recipient.id

    with SessionDB() as session:
        recipient = session.query(User).filter_by(email=member_email).first()
        assert ai_accessible_documents([document_id], recipient, session) == []

    grant = asyncio.run(req("POST", f"/api/v1/documents/{document_id}/shares", headers=owner, json={"recipient_user_id": recipient_id, "permission": "viewer"}))
    assert grant.status_code == 201
    with SessionDB() as session:
        recipient = session.query(User).filter_by(email=member_email).first()
        allowed = ai_accessible_documents([document_id], recipient, session)
        assert [doc.id for doc in allowed] == [document_id]

    revoked = asyncio.run(req("DELETE", f"/api/v1/documents/{document_id}/shares/{grant.json()['id']}", headers=owner))
    assert revoked.status_code == 204
    with SessionDB() as session:
        recipient = session.query(User).filter_by(email=member_email).first()
        assert ai_accessible_documents([document_id], recipient, session) == []

def test_resume_and_session_member_shares_are_read_only_revocable_and_membership_bound():
    from helpu import SessionDB, User, Resume, CopilotSession, WorkspaceMembership, OrganizationMembership

    owner, owner_email = auth()
    member, member_email = auth()
    outsider, _ = auth()
    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Resume Session Share QA"}))
    workspace_id = created.json()["default_workspace"]["id"]
    added = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": member_email, "role": "member"}))
    assert added.status_code == 201

    with SessionDB() as session:
        owner_user = session.query(User).filter_by(email=owner_email).first()
        resume = Resume(user_id=owner_user.id, workspace_id=workspace_id, filename="shared-cv.txt", content="Resume confidential text", extracted='{"skills":["Python"]}')
        copilot_session = CopilotSession(user_id=owner_user.id, workspace_id=workspace_id, title="Architecture review", kind="meeting")
        session.add_all([resume, copilot_session])
        session.commit()
        resume_id, session_id = resume.id, copilot_session.id
        recipient = session.query(User).filter_by(email=member_email).first()
        recipient_id = recipient.id

    assert asyncio.run(req("GET", f"/api/v1/shared/resumes/{resume_id}", headers=member)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/shared/sessions/{session_id}", headers=member)).status_code == 404

    resume_grant = asyncio.run(req("POST", f"/api/v1/resumes/{resume_id}/shares", headers=owner, json={"recipient_user_id": recipient_id, "permission": "viewer"}))
    session_grant = asyncio.run(req("POST", f"/api/v1/sessions/{session_id}/member-shares", headers=owner, json={"recipient_user_id": recipient_id, "permission": "viewer"}))
    assert resume_grant.status_code == 201 and session_grant.status_code == 201

    resume_read = asyncio.run(req("GET", f"/api/v1/shared/resumes/{resume_id}", headers=member))
    session_read = asyncio.run(req("GET", f"/api/v1/shared/sessions/{session_id}", headers=member))
    assert resume_read.status_code == 200 and resume_read.json()["read_only"] is True
    assert resume_read.json()["content"] == "Resume confidential text"
    assert session_read.status_code == 200 and session_read.json()["read_only"] is True
    assert session_read.json()["title"] == "Architecture review"
    assert asyncio.run(req("GET", f"/api/v1/shared/resumes/{resume_id}", headers=outsider)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/shared/sessions/{session_id}", headers=outsider)).status_code == 404
    assert any(row["id"] == resume_id for row in asyncio.run(req("GET", "/api/v1/shared/resumes", headers=member)).json())
    assert any(row["id"] == session_id for row in asyncio.run(req("GET", "/api/v1/shared/sessions", headers=member)).json())

    revoked_resume = asyncio.run(req("DELETE", f"/api/v1/resumes/{resume_id}/shares/{resume_grant.json()['id']}", headers=owner))
    revoked_session = asyncio.run(req("DELETE", f"/api/v1/sessions/{session_id}/member-shares/{session_grant.json()['id']}", headers=owner))
    assert revoked_resume.status_code == 204 and revoked_session.status_code == 204
    assert asyncio.run(req("GET", f"/api/v1/shared/resumes/{resume_id}", headers=member)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/shared/sessions/{session_id}", headers=member)).status_code == 404

    # Re-grant and then suspend workspace membership: the membership check must still block access.
    resume_grant = asyncio.run(req("POST", f"/api/v1/resumes/{resume_id}/shares", headers=owner, json={"recipient_user_id": recipient_id, "permission": "viewer"}))
    session_grant = asyncio.run(req("POST", f"/api/v1/sessions/{session_id}/member-shares", headers=owner, json={"recipient_user_id": recipient_id, "permission": "viewer"}))
    suspended = asyncio.run(req("DELETE", f"/api/v1/workspaces/{workspace_id}/members/{recipient_id}", headers=owner))
    assert suspended.status_code == 204
    assert asyncio.run(req("GET", f"/api/v1/shared/resumes/{resume_id}", headers=member)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/shared/sessions/{session_id}", headers=member)).status_code == 404



def test_workspace_member_role_status_controls_and_owner_protection():
    owner, _ = auth()
    admin, admin_email = auth()
    member, member_email = auth()
    created = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Member Governance QA"}))
    workspace_id = created.json()["default_workspace"]["id"]

    added_admin = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": admin_email, "role": "member"}))
    added_member = asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": member_email, "role": "member"}))
    assert added_admin.status_code == 201 and added_member.status_code == 201

    promoted = asyncio.run(req("PATCH", f"/api/v1/workspaces/{workspace_id}/members/{added_admin.json()['user_id']}", headers=owner, json={"role": "admin"}))
    assert promoted.status_code == 200 and promoted.json()["role"] == "admin"

    # Admins may manage ordinary member roles, but only the owner may grant admin.
    denied_admin_promotion = asyncio.run(req("PATCH", f"/api/v1/workspaces/{workspace_id}/members/{added_member.json()['user_id']}", headers=admin, json={"role": "admin"}))
    assert denied_admin_promotion.status_code == 403
    changed_to_viewer = asyncio.run(req("PATCH", f"/api/v1/workspaces/{workspace_id}/members/{added_member.json()['user_id']}", headers=admin, json={"role": "viewer"}))
    assert changed_to_viewer.status_code == 200 and changed_to_viewer.json()["role"] == "viewer"

    suspended = asyncio.run(req("PATCH", f"/api/v1/workspaces/{workspace_id}/members/{added_member.json()['user_id']}", headers=owner, json={"status": "suspended"}))
    assert suspended.status_code == 200 and suspended.json()["status"] == "suspended"
    reactivated = asyncio.run(req("PATCH", f"/api/v1/workspaces/{workspace_id}/members/{added_member.json()['user_id']}", headers=owner, json={"status": "active"}))
    assert reactivated.status_code == 200 and reactivated.json()["status"] == "active"

    owner_row = asyncio.run(req("GET", f"/api/v1/workspaces/{workspace_id}/members", headers=owner)).json()
    owner_member = next(row for row in owner_row if row["role"] == "owner")
    owner_change = asyncio.run(req("PATCH", f"/api/v1/workspaces/{workspace_id}/members/{owner_member['user_id']}", headers=owner, json={"role": "member"}))
    assert owner_change.status_code == 409
    self_suspend = asyncio.run(req("PATCH", f"/api/v1/workspaces/{workspace_id}/members/{owner_member['user_id']}", headers=owner, json={"status": "suspended"}))
    assert self_suspend.status_code == 409

def test_organization_member_admin_controls_and_workspace_access_revocation():
    from helpu import SessionDB, OrganizationMembership, WorkspaceMembership

    owner, _ = auth()
    member, member_email = auth()
    outsider, _ = auth()
    organization = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Org Governance"}))
    organization_id = organization.json()["id"]
    workspace_id = organization.json()["default_workspace"]["id"]
    assert asyncio.run(req("POST", f"/api/v1/workspaces/{workspace_id}/members", headers=owner, json={"email": member_email, "role": "member"})).status_code == 201

    listed = asyncio.run(req("GET", f"/api/v1/organizations/{organization_id}/members", headers=owner))
    assert listed.status_code == 200
    member_row = next(row for row in listed.json() if row["email"] == member_email)
    assert member_row["role"] == "member"

    assert asyncio.run(req("GET", f"/api/v1/organizations/{organization_id}/members", headers=member)).status_code == 403
    assert asyncio.run(req("PATCH", f"/api/v1/organizations/{organization_id}/members/{member_row['user_id']}", headers=member, json={"role": "admin"})).status_code == 403
    assert asyncio.run(req("PATCH", f"/api/v1/organizations/{organization_id}/members/{member_row['user_id']}", headers=owner, json={"role": "admin"})).status_code == 200

    suspended = asyncio.run(req("PATCH", f"/api/v1/organizations/{organization_id}/members/{member_row['user_id']}", headers=owner, json={"status": "suspended"}))
    assert suspended.status_code == 200 and suspended.json()["status"] == "suspended"
    workspaces = asyncio.run(req("GET", f"/api/v1/workspaces?organization_id={organization_id}", headers=member))
    assert workspaces.status_code == 200 and all(row["id"] != workspace_id for row in workspaces.json())

    with SessionDB() as session:
        org_member = session.query(OrganizationMembership).filter_by(organization_id=organization_id, user_id=member_row["user_id"]).first()
        workspace_member = session.query(WorkspaceMembership).filter_by(workspace_id=workspace_id, user_id=member_row["user_id"]).first()
        assert org_member.status == "suspended"
        assert workspace_member.status == "suspended"

    assert asyncio.run(req("PATCH", f"/api/v1/organizations/{organization_id}/members/{member_row['user_id']}", headers=owner, json={"status": "active"})).status_code == 200
    assert asyncio.run(req("GET", f"/api/v1/workspaces?organization_id={organization_id}", headers=member)).json()[0]["id"] == workspace_id
    assert asyncio.run(req("PATCH", f"/api/v1/organizations/{organization_id}/members/{member_row['user_id']}", headers=owner, json={"status": "suspended"})).status_code == 200
    assert asyncio.run(req("PATCH", f"/api/v1/organizations/{organization_id}/members/{member_row['user_id']}", headers=owner, json={"role": "member"})).status_code == 200
    owner_row = next(row for row in listed.json() if row["role"] == "owner")
    assert asyncio.run(req("PATCH", f"/api/v1/organizations/{organization_id}/members/{owner_row['user_id']}", headers=owner, json={"role": "member"})).status_code == 409
    assert asyncio.run(req("GET", f"/api/v1/organizations/{organization_id}/members", headers=outsider)).status_code == 403

def test_transcription_websocket_enforces_email_verification_policy(monkeypatch):
    from fastapi.testclient import TestClient
    from helpu import SessionDB, User, EmailStatus

    headers, email = auth()
    monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "true")
    with SessionDB() as session:
        user = session.query(User).filter(User.email == email).first()
        status = session.query(EmailStatus).filter_by(user_id=user.id).first()
        assert status is not None
        status.verified = 0
        session.commit()

    raw_token = headers["Authorization"].split(" ", 1)[1]
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/ws/transcription") as websocket:
            websocket.send_json({"token": raw_token})
            message = websocket.receive_json()
            assert message["type"] == "error"
            assert "Verify your email" in message["message"]
            from starlette.websockets import WebSocketDisconnect
            try:
                websocket.receive_json()
                assert False, "WebSocket should close after verification rejection"
            except WebSocketDisconnect:
                pass




def test_cross_organization_resources_and_shares_are_isolated():
    from helpu import (
        SessionDB, User, Document, Resume, CopilotSession,
        ai_accessible_documents,
    )

    owner, owner_email = auth()
    outsider, outsider_email = auth()

    org_a = asyncio.run(req("POST", "/api/v1/organizations", headers=owner, json={"name": "NOVA Tenant A"}))
    org_b = asyncio.run(req("POST", "/api/v1/organizations", headers=outsider, json={"name": "NOVA Tenant B"}))
    assert org_a.status_code == 201 and org_b.status_code == 201
    workspace_a = org_a.json()["default_workspace"]["id"]
    workspace_b = org_b.json()["default_workspace"]["id"]

    with SessionDB() as session:
        owner_user = session.query(User).filter_by(email=owner_email).first()
        outsider_user = session.query(User).filter_by(email=outsider_email).first()
        document = Document(
            user_id=owner_user.id, workspace_id=workspace_a,
            filename="tenant-a-private.txt", content="Tenant A confidential content",
        )
        resume = Resume(
            user_id=owner_user.id, workspace_id=workspace_a,
            filename="tenant-a-resume.txt", content="Tenant A resume", extracted="{}",
        )
        meeting = CopilotSession(
            user_id=owner_user.id, workspace_id=workspace_a,
            title="Tenant A meeting", kind="meeting",
        )
        session.add_all([document, resume, meeting])
        session.commit()
        document_id, resume_id, meeting_id = document.id, resume.id, meeting.id
        outsider_id = outsider_user.id

    # Guessed IDs and an unrelated tenant's workspace must not reveal records.
    assert asyncio.run(req("GET", f"/api/v1/documents?workspace_id={workspace_a}", headers=outsider)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/sessions/{meeting_id}", headers=outsider)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/resumes/{resume_id}", headers=outsider)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/shared/documents/{document_id}", headers=outsider)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/shared/resumes/{resume_id}", headers=outsider)).status_code == 404
    assert asyncio.run(req("GET", f"/api/v1/shared/sessions/{meeting_id}", headers=outsider)).status_code == 404

    # An administrator from Tenant A cannot administer Tenant B's workspace.
    foreign_workspace_admin = asyncio.run(req(
        "POST", f"/api/v1/workspaces/{workspace_b}/members",
        headers=owner, json={"email": owner_email, "role": "member"},
    ))
    assert foreign_workspace_admin.status_code == 403

    # A user who belongs only to Tenant B cannot receive a direct share for
    # Tenant A's resource.
    with SessionDB() as session:
        outsider_user = session.query(User).filter_by(email=outsider_email).first()
        outsider_id = outsider_user.id

    cross_org_share = asyncio.run(req(
        "POST", f"/api/v1/documents/{document_id}/shares", headers=owner,
        json={"recipient_user_id": outsider_id, "permission": "viewer"},
    ))
    assert cross_org_share.status_code == 404

    with SessionDB() as session:
        outsider_user = session.query(User).filter_by(email=outsider_email).first()
        assert ai_accessible_documents([document_id], outsider_user, session) == []

    assert asyncio.run(req(
        "GET", f"/api/v1/workspaces?organization_id={org_a.json()['id']}", headers=outsider,
    )).json() == []
    assert asyncio.run(req(
        "GET", f"/api/v1/organizations/{org_a.json()['id']}/members", headers=outsider,
    )).status_code == 403


def test_transcription_websocket_enforces_workspace_membership_and_write_role(monkeypatch):
    from fastapi.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect
    from helpu import SessionDB, User, WorkspaceMembership

    owner_headers, owner_email = auth()
    outsider_headers, _ = auth()
    organization = asyncio.run(req(
        "POST", "/api/v1/organizations", headers=owner_headers,
        json={"name": "NOVA Live Audio Workspace"},
    ))
    assert organization.status_code == 201
    workspace_id = organization.json()["default_workspace"]["id"]
    owner_token = owner_headers["Authorization"].split(" ", 1)[1]
    outsider_token = outsider_headers["Authorization"].split(" ", 1)[1]

    with TestClient(app) as client:
        # A valid account from another organization cannot open this workspace's stream.
        with client.websocket_connect("/api/v1/ws/transcription") as websocket:
            websocket.send_json({"token": outsider_token, "workspace_id": workspace_id})
            denied = websocket.receive_json()
            assert denied["type"] == "error"
            assert "Workspace not found" in denied["message"]
            try:
                websocket.receive_json()
                assert False, "Foreign workspace connection must close"
            except WebSocketDisconnect:
                pass

    # A workspace viewer is authenticated but cannot initiate a write-capable
    # collaboration stream for that workspace.
    with SessionDB() as session:
        user = session.query(User).filter_by(email=owner_email).first()
        membership = session.query(WorkspaceMembership).filter_by(
            workspace_id=workspace_id, user_id=user.id,
        ).first()
        membership.role = "viewer"
        session.commit()

    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/ws/transcription") as websocket:
            websocket.send_json({"token": owner_token, "workspace_id": workspace_id})
            denied = websocket.receive_json()
            assert denied["type"] == "error"
            assert "Viewer role" in denied["message"]
            try:
                websocket.receive_json()
                assert False, "Viewer workspace connection must close"
            except WebSocketDisconnect:
                pass


def test_meeting_and_session_exports_do_not_cross_user_boundaries():
    from helpu import SessionDB, User, CopilotSession, Message

    owner_headers, owner_email = auth()
    outsider_headers, _ = auth()
    organization = asyncio.run(req(
        "POST", "/api/v1/organizations", headers=owner_headers,
        json={"name": "NOVA Export Isolation"},
    ))
    assert organization.status_code == 201
    workspace_id = organization.json()["default_workspace"]["id"]

    with SessionDB() as session:
        owner = session.query(User).filter_by(email=owner_email).first()
        meeting = CopilotSession(
            user_id=owner.id, workspace_id=workspace_id,
            title="Private export meeting", kind="meeting",
        )
        ordinary = CopilotSession(
            user_id=owner.id, workspace_id=workspace_id,
            title="Private export session", kind="chat",
        )
        session.add_all([meeting, ordinary])
        session.flush()
        session.add(Message(session_id=ordinary.id, role="assistant", content="private export payload"))
        session.commit()
        meeting_id, ordinary_id = meeting.id, ordinary.id

    # Both export routes are owner-only. Workspace membership alone does not
    # imply export permission, and a guessed meeting ID must not disclose data.
    denied_meeting = asyncio.run(req(
        "GET", f"/api/v1/meetings/{meeting_id}/export", headers=outsider_headers,
    ))
    assert denied_meeting.status_code == 404

    outsider_export = asyncio.run(req(
        "GET", "/api/v1/export/sessions", headers=outsider_headers,
    ))
    assert outsider_export.status_code == 200
    assert all(item["id"] not in {meeting_id, ordinary_id} for item in outsider_export.json()["sessions"])

    owner_export = asyncio.run(req(
        "GET", "/api/v1/export/sessions", headers=owner_headers,
    ))
    assert owner_export.status_code == 200
    exported_ids = {item["id"] for item in owner_export.json()["sessions"]}
    assert {meeting_id, ordinary_id}.issubset(exported_ids)
