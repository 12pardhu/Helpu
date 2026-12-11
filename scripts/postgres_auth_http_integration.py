"""Run real FastAPI auth endpoints against disposable PostgreSQL roles.

The app is imported only after both database URLs and the expected restricted
role are configured. Never run this against production or a shared database.
"""
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def assert_share_owner_fk_rejects(session, model, share_id: int, invalid_owner_id: int, expected_owner_id: int, label: str) -> None:
    from sqlalchemy.exc import IntegrityError

    try:
        with session.begin_nested():
            session.query(model).filter(model.id == share_id).update(
                {"owner_user_id": invalid_owner_id}, synchronize_session=False
            )
            session.flush()
    except IntegrityError:
        pass
    else:
        raise AssertionError(f"{label}: database accepted a mismatched share owner")

    actual_owner_id = session.query(model.owner_user_id).filter(model.id == share_id).scalar()
    if actual_owner_id != expected_owner_id:
        raise AssertionError(
            f"{label}: owner changed after rejected update; expected {expected_owner_id}, got {actual_owner_id}"
        )


def main() -> int:
    primary_url = os.getenv("DATABASE_URL", "").strip()
    auth_url = os.getenv("NOVA_AUTH_DATABASE_URL", "").strip()
    expected_role = os.getenv("NOVA_AUTH_RUNTIME_ROLE", "").strip()
    if not all((primary_url, auth_url, expected_role)):
        print("FAIL: DATABASE_URL, NOVA_AUTH_DATABASE_URL, and NOVA_AUTH_RUNTIME_ROLE are required")
        return 2
    os.environ.setdefault("JWT_SECRET", secrets.token_urlsafe(48))
    os.environ.setdefault("ENVIRONMENT", "ci")
    os.environ.setdefault("AUTO_CREATE_TABLES", "false")
    os.environ.setdefault("REQUIRE_EMAIL_VERIFICATION", "true")

    import helpu as api
    from fastapi.testclient import TestClient

    if api.auth_engine is None:
        print("FAIL: dedicated auth engine was not configured")
        return 2

    email = f"nova-http-auth-{secrets.token_hex(8)}@example.com"
    password = "Initial-Probe-Password-2026!"
    new_password = "Rotated-Probe-Password-2026!"
    user_id = None
    member_user_id = None
    member_access_token = None
    organization_id = None
    workspace_id = None
    foreign_organization_id = None
    foreign_workspace_id = None
    checks = []

    try:
        with api.SessionDB() as primary:
            user = api.User(email=email, name="NOVA HTTP Auth Probe", password=api.hashpw(password))
            primary.add(user)
            primary.flush()
            user_id = user.id
            primary.add(api.EmailStatus(user_id=user_id, verified=0))
            primary.add(api.UserPlan(user_id=user_id, plan="free", status="active"))
            primary.commit()

        client = TestClient(api.app)
        bad_login = client.post("/api/v1/auth/login", json={"email": email, "password": "incorrect"})
        assert bad_login.status_code == 401, f"wrong password status={bad_login.status_code}: {bad_login.text}"
        unknown_login = client.post("/api/v1/auth/login", json={
            "email": f"absent-{secrets.token_hex(6)}@example.com", "password": "incorrect",
        })
        assert unknown_login.status_code == bad_login.status_code
        assert unknown_login.json() == bad_login.json(), "login response leaks account existence"
        checks.append("wrong-password rejection and login account-enumeration resistance")

        # Recovery endpoints must not reveal whether an account exists.
        for path, payload in (
            ("/api/v1/auth/request-password-reset", {"email": email}),
            ("/api/v1/auth/request-verification", {"email": email}),
        ):
            known = client.post(path, json=payload)
            unknown_payload = {"email": f"absent-{secrets.token_hex(6)}@example.com"}
            unknown = client.post(path, json=unknown_payload)
            assert known.status_code == unknown.status_code == 200, f"{path} status mismatch"
            assert known.json() == unknown.json(), f"{path} leaks account existence"
        checks.append("password-reset and verification account-enumeration resistance")

        login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200, f"login status={login.status_code}: {login.text}"
        access_before_reset = login.json()["access_token"]
        refresh_initial = login.json()["refresh_token"]
        tampered_access = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {access_before_reset}.tampered"},
        )
        assert tampered_access.status_code == 401, f"tampered access token status={tampered_access.status_code}"

        expired_refresh_secret = secrets.token_urlsafe(48)
        with api.SessionDB() as primary:
            primary.add(api.RefreshToken(
                user_id=user_id,
                token_hash=api.hashlib.sha256(expired_refresh_secret.encode()).hexdigest(),
                expires=datetime.now(timezone.utc) - timedelta(minutes=1),
                revoked=0,
            ))
            primary.commit()
        expired_refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": expired_refresh_secret})
        assert expired_refresh.status_code == 401, f"expired refresh token status={expired_refresh.status_code}"

        gated = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_before_reset}"})
        assert gated.status_code == 403, f"unverified account gate status={gated.status_code}"
        checks.append("login and unverified-account access gate")

        rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_initial})
        assert rotated.status_code == 200, f"refresh status={rotated.status_code}: {rotated.text}"
        refresh_rotated = rotated.json()["refresh_token"]
        replay = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_initial})
        assert replay.status_code == 401, f"refresh replay status={replay.status_code}"

        # Two independent HTTP clients race the same refresh token. The row lock
        # must allow exactly one request to rotate it successfully.
        concurrent_login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert concurrent_login.status_code == 200, f"concurrent-test login status={concurrent_login.status_code}"
        concurrent_refresh = concurrent_login.json()["refresh_token"]

        def post_in_isolated_client(path, payload):
            with TestClient(api.app) as isolated_client:
                return isolated_client.post(path, json=payload)

        with ThreadPoolExecutor(max_workers=2) as pool:
            refresh_results = list(pool.map(
                lambda _: post_in_isolated_client("/api/v1/auth/refresh", {"refresh_token": concurrent_refresh}),
                range(2),
            ))
        refresh_statuses = sorted(response.status_code for response in refresh_results)
        assert refresh_statuses == [200, 401], f"concurrent refresh statuses={refresh_statuses}"
        refresh_rotated = next(response.json()["refresh_token"] for response in refresh_results if response.status_code == 200)
        checks.append("refresh rotation, replay rejection, and concurrent single-winner guarantee")

        logout = client.post("/api/v1/auth/logout", json={"refresh_token": refresh_rotated})
        assert logout.status_code == 200, f"logout status={logout.status_code}"
        after_logout = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_rotated})
        assert after_logout.status_code == 401, f"post-logout refresh status={after_logout.status_code}"
        checks.append("logout revocation")

        # Start a fresh authenticated session so password reset must revoke a live refresh token.
        reset_session = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert reset_session.status_code == 200, f"pre-reset login status={reset_session.status_code}"
        access_before_reset = reset_session.json()["access_token"]
        refresh_before_reset = reset_session.json()["refresh_token"]

        reset_secret = secrets.token_urlsafe(36)
        with api.SessionDB() as primary:
            primary.add(api.AccountToken(
                user_id=user_id, purpose="reset",
                token_hash=api.account_token_hash(reset_secret),
                expires=datetime.now(timezone.utc) + timedelta(minutes=20), used=0,
            ))
            primary.commit()

        expired_reset_secret = secrets.token_urlsafe(36)
        with api.SessionDB() as primary:
            primary.add(api.AccountToken(
                user_id=user_id, purpose="reset",
                token_hash=api.account_token_hash(expired_reset_secret),
                expires=datetime.now(timezone.utc) - timedelta(minutes=1), used=0,
            ))
            primary.commit()
        expired_reset = client.post("/api/v1/auth/reset-password", json={
            "email": email, "token": expired_reset_secret, "new_password": new_password,
        })
        assert expired_reset.status_code == 400, f"expired reset token status={expired_reset.status_code}"

        mismatch = client.post("/api/v1/auth/reset-password", json={
            "email": "wrong-owner@example.com", "token": reset_secret, "new_password": new_password,
        })
        assert mismatch.status_code == 400, f"reset email mismatch status={mismatch.status_code}"
        def reset_in_isolated_client(_):
            return post_in_isolated_client("/api/v1/auth/reset-password", {
                "email": email, "token": reset_secret, "new_password": new_password,
            })

        with ThreadPoolExecutor(max_workers=2) as pool:
            reset_results = list(pool.map(reset_in_isolated_client, range(2)))
        reset_statuses = sorted(response.status_code for response in reset_results)
        assert reset_statuses == [200, 400], f"concurrent reset statuses={reset_statuses}"
        old_password_login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert old_password_login.status_code == 401, f"old password status={old_password_login.status_code}"
        stale_access = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_before_reset}"})
        assert stale_access.status_code == 401, f"pre-reset access token status={stale_access.status_code}"
        stale_refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_before_reset})
        assert stale_refresh.status_code == 401, f"pre-reset refresh token status={stale_refresh.status_code}"
        checks.append("password reset, owner binding, one-time token, and access/refresh session invalidation")

        new_login = client.post("/api/v1/auth/login", json={"email": email, "password": new_password})
        assert new_login.status_code == 200, f"new-password login status={new_login.status_code}"
        new_access = new_login.json()["access_token"]

        verify_secret = secrets.token_urlsafe(36)
        with api.SessionDB() as primary:
            primary.add(api.AccountToken(
                user_id=user_id, purpose="verify",
                token_hash=api.account_token_hash(verify_secret),
                expires=datetime.now(timezone.utc) + timedelta(minutes=20), used=0,
            ))
            primary.commit()

        expired_verify_secret = secrets.token_urlsafe(36)
        with api.SessionDB() as primary:
            primary.add(api.AccountToken(
                user_id=user_id, purpose="verify",
                token_hash=api.account_token_hash(expired_verify_secret),
                expires=datetime.now(timezone.utc) - timedelta(minutes=1), used=0,
            ))
            primary.commit()
        expired_verify = client.get("/api/v1/auth/verify-email", params={
            "email": email, "token": expired_verify_secret,
        })
        assert expired_verify.status_code == 400, f"expired verification token status={expired_verify.status_code}"

        verify_mismatch = client.get("/api/v1/auth/verify-email", params={
            "email": "wrong-owner@example.com", "token": verify_secret,
        })
        assert verify_mismatch.status_code == 400, f"verification email mismatch status={verify_mismatch.status_code}"
        verified = client.get("/api/v1/auth/verify-email", params={"email": email, "token": verify_secret})
        assert verified.status_code == 200, f"email verification status={verified.status_code}: {verified.text}"
        verify_replay = client.get("/api/v1/auth/verify-email", params={"email": email, "token": verify_secret})
        assert verify_replay.status_code == 400, f"verification replay status={verify_replay.status_code}"
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"})
        assert me.status_code == 200, f"verified account access status={me.status_code}"
        checks.append("email verification, owner binding, replay rejection, and access restoration")

        # Exercise real tenant membership lifecycle through authenticated APIs.
        member_email = f"nova-http-member-{secrets.token_hex(8)}@example.com"
        with api.SessionDB() as primary:
            primary_user = primary.get(api.User, user_id)
            primary_status = primary.scalar(
                api.select(api.EmailStatus).where(api.EmailStatus.user_id == user_id)
            )
            primary_status.verified = 1
            organization = api.Organization(
                name="NOVA HTTP Tenant Probe",
                slug=f"nova-http-tenant-{secrets.token_hex(5)}",
                created_by_user_id=user_id,
                status="active",
            )
            primary.add(organization)
            primary.flush()
            organization_id = organization.id
            workspace = api.Workspace(
                organization_id=organization.id,
                name="Security Integration",
                slug="security-integration",
                kind="team",
                created_by_user_id=user_id,
                status="active",
            )
            primary.add(workspace)
            primary.flush()
            workspace_id = workspace.id
            primary.add(api.OrganizationMembership(
                organization_id=organization.id, user_id=user_id, role="owner", status="active"
            ))
            primary.add(api.WorkspaceMembership(
                workspace_id=workspace.id, user_id=user_id, role="owner", status="active"
            ))
            member = api.User(
                email=member_email, name="NOVA HTTP Member Probe",
                password=api.hashpw("Member-Probe-Password-2026!"),
            )
            primary.add(member)
            primary.flush()
            member_user_id = member.id
            # Build the probe JWT while the ORM instance is still attached.
            member_access_token = api.token(member)
            primary.add(api.EmailStatus(user_id=member_user_id, verified=1))
            primary.add(api.UserPlan(user_id=member_user_id, plan="free", status="active"))
            primary.add(api.OrganizationMembership(
                organization_id=organization.id, user_id=member_user_id, role="member", status="active"
            ))
            primary.add(api.WorkspaceMembership(
                workspace_id=workspace.id, user_id=member_user_id, role="member", status="active"
            ))
            # A second tenant owned by the same account, but with no membership
            # for the member, provides a real cross-tenant IDOR regression fixture.
            foreign_org = api.Organization(
                name="NOVA Foreign Tenant Probe",
                slug=f"nova-foreign-tenant-{secrets.token_hex(5)}",
                created_by_user_id=user_id,
                status="active",
            )
            primary.add(foreign_org)
            primary.flush()
            foreign_organization_id = foreign_org.id
            foreign_workspace = api.Workspace(
                organization_id=foreign_org.id,
                name="Foreign Security Workspace",
                slug="foreign-security",
                kind="team",
                created_by_user_id=user_id,
                status="active",
            )
            primary.add(foreign_workspace)
            primary.flush()
            foreign_workspace_id = foreign_workspace.id
            primary.add(api.OrganizationMembership(
                organization_id=foreign_org.id, user_id=user_id, role="owner", status="active"
            ))
            primary.add(api.WorkspaceMembership(
                workspace_id=foreign_workspace.id, user_id=user_id, role="owner", status="active"
            ))
            primary.commit()

        owner_headers = {"Authorization": f"Bearer {new_access}"}
        member_headers = {"Authorization": f"Bearer {member_access_token}"}
        member_workspaces = client.get("/api/v1/workspaces", headers=member_headers)
        assert member_workspaces.status_code == 200, f"member workspace list status={member_workspaces.status_code}"
        assert any(item["id"] == workspace_id for item in member_workspaces.json()), "active member cannot see workspace"
        member_owned_session = client.post(
            "/api/v1/sessions",
            json={"title": "Member workspace session", "session_type": "general", "workspace_id": workspace_id},
            headers=member_headers,
        )
        assert member_owned_session.status_code == 201, (
            f"member session creation status={member_owned_session.status_code}: {member_owned_session.text}"
        )
        member_owned_session_id = member_owned_session.json()["id"]
        foreign_workspace_read = client.get(
            f"/api/v1/sessions?workspace_id={foreign_workspace_id}", headers=member_headers
        )
        assert foreign_workspace_read.status_code == 404, (
            f"cross-tenant workspace ID was not rejected: {foreign_workspace_read.status_code}"
        )
        checks.append("cross-tenant workspace identifier is rejected by authenticated API")

        # Verify the document-sharing grant is live only while the owner keeps it active.
        uploaded = client.post(
            "/api/v1/documents",
            headers=owner_headers,
            files={"file": ("tenant-probe.txt", b"NOVA tenant sharing probe", "text/plain")},
            data={"workspace_id": str(workspace_id)},
        )
        assert uploaded.status_code == 201, f"workspace document upload status={uploaded.status_code}: {uploaded.text}"
        document_id = uploaded.json()["id"]
        owner_collection = client.post(
            "/api/v1/collections",
            json={"name": "Owner knowledge", "workspace_id": workspace_id},
            headers=owner_headers,
        )
        assert owner_collection.status_code == 201, (
            f"owner collection create status={owner_collection.status_code}: {owner_collection.text}"
        )
        owner_collection_id = owner_collection.json()["id"]
        owner_document_move = client.patch(
            f"/api/v1/documents/{document_id}",
            json={"collection_id": owner_collection_id},
            headers=owner_headers,
        )
        assert owner_document_move.status_code == 200, (
            f"owner document collection assignment status={owner_document_move.status_code}: {owner_document_move.text}"
        )

        # Collections are private to their owner even when both users are active
        # members of the same workspace.
        member_collection = client.post(
            "/api/v1/collections",
            json={"name": "Member-private knowledge", "workspace_id": workspace_id},
            headers=member_headers,
        )
        assert member_collection.status_code == 201, (
            f"member collection create status={member_collection.status_code}: {member_collection.text}"
        )
        member_collection_id = member_collection.json()["id"]
        owner_collections = client.get(
            f"/api/v1/collections?workspace_id={workspace_id}", headers=owner_headers
        )
        assert owner_collections.status_code == 200 and all(
            item["id"] != member_collection_id for item in owner_collections.json()
        ), "workspace membership exposed another user's private knowledge collection"
        foreign_collection_move = client.patch(
            f"/api/v1/documents/{document_id}",
            json={"collection_id": member_collection_id},
            headers=owner_headers,
        )
        assert foreign_collection_move.status_code == 404, (
            f"document was moved into another user's collection: {foreign_collection_move.status_code}"
        )
        with api.SessionDB() as primary:
            from sqlalchemy.exc import IntegrityError

            try:
                with primary.begin_nested():
                    primary.query(api.Document).filter(api.Document.id == document_id).update(
                        {"collection_id": member_collection_id}, synchronize_session=False
                    )
                    primary.flush()
                    # The collection-owner FK is deferred so account deletion can
                    # cascade through both parent tables. Force it now inside the
                    # savepoint to verify the cross-owner write is rejected.
                    primary.execute(api.text("SET CONSTRAINTS fk_documents_collection_owner IMMEDIATE"))
            except IntegrityError:
                pass
            else:
                raise AssertionError("database accepted a document link to another user's collection")

            try:
                with primary.begin_nested():
                    primary.add(api.DocumentChunk(
                        document_id=document_id,
                        user_id=member_user_id,
                        filename="forged-chunk.txt",
                        chunk_index=999,
                        content="This chunk belongs to a different user.",
                    ))
                    primary.flush()
            except IntegrityError:
                pass
            else:
                raise AssertionError("database accepted a document chunk with a mismatched owner")
        checks.append("private knowledge collections, same-owner document links, and document-chunk owner integrity")

        shared = client.post(
            f"/api/v1/documents/{document_id}/shares",
            json={"recipient_user_id": member_user_id, "permission": "viewer"},
            headers=owner_headers,
        )
        assert shared.status_code == 201, f"document share status={shared.status_code}: {shared.text}"
        shared_list = client.get("/api/v1/shared/documents", headers=member_headers)
        assert shared_list.status_code == 200 and any(
            item["id"] == document_id for item in shared_list.json()
        ), "active recipient cannot see explicitly shared document"
        shared_read = client.get(f"/api/v1/shared/documents/{document_id}", headers=member_headers)
        assert shared_read.status_code == 200 and shared_read.json()["read_only"] is True, (
            f"shared document read status={shared_read.status_code}: {shared_read.text}"
        )

        # Organization suspension must invalidate an otherwise-active workspace
        # share on the very next request.
        with api.SessionDB() as primary:
            primary.query(api.Organization).filter(api.Organization.id == organization_id).update(
                {"status": "suspended"}, synchronize_session=False
            )
            primary.commit()
        org_suspended_shared_list = client.get("/api/v1/shared/documents", headers=member_headers)
        owner_suspended_collections = client.get("/api/v1/collections", headers=owner_headers)
        owner_suspended_documents = client.get("/api/v1/documents", headers=owner_headers)
        assert owner_suspended_collections.status_code == 200 and all(
            item["id"] != owner_collection_id for item in owner_suspended_collections.json()
        ), "suspended organization left workspace knowledge collection visible"
        assert owner_suspended_documents.status_code == 200 and all(
            item["id"] != document_id for item in owner_suspended_documents.json()
        ), "suspended organization left workspace document visible"
        org_suspended_shared_read = client.get(
            f"/api/v1/shared/documents/{document_id}", headers=member_headers
        )
        assert org_suspended_shared_list.status_code == 200 and all(
            item["id"] != document_id for item in org_suspended_shared_list.json()
        ), "organization suspension did not hide shared document"
        assert org_suspended_shared_read.status_code == 404, (
            f"organization suspension left shared document readable: {org_suspended_shared_read.status_code}"
        )
        with api.SessionDB() as primary:
            primary.query(api.Organization).filter(api.Organization.id == organization_id).update(
                {"status": "active"}, synchronize_session=False
            )
            primary.commit()

        # The composite tenant FK must make an owner/resource mismatch
        # unrepresentable, even for direct SQL writes.
        with api.SessionDB() as primary:
            assert_share_owner_fk_rejects(
                primary, api.DocumentShare, shared.json()["id"], member_user_id, user_id, "document share"
            )
        revoked_share = client.delete(
            f"/api/v1/documents/{document_id}/shares/{shared.json()['id']}",
            headers=owner_headers,
        )
        assert revoked_share.status_code == 204, f"document share revocation status={revoked_share.status_code}"
        after_share_revocation = client.get("/api/v1/shared/documents", headers=member_headers)
        assert after_share_revocation.status_code == 200 and all(
            item["id"] != document_id for item in after_share_revocation.json()
        ), "revoked document remained visible in shared list"
        revoked_document_read = client.get(
            f"/api/v1/shared/documents/{document_id}", headers=member_headers
        )
        assert revoked_document_read.status_code == 404, (
            f"revoked document remained readable: {revoked_document_read.status_code}"
        )
        # Exercise the same owner, organization-state and revocation invariants
        # for shared resumes and sessions, not only documents.
        with api.SessionDB() as primary:
            resume = api.Resume(
                user_id=user_id,
                workspace_id=workspace_id,
                filename="tenant-probe-resume.txt",
                content="NOVA resume share authorization probe",
                extracted="{}",
            )
            primary.add(resume)
            primary.commit()
            primary.refresh(resume)
            resume_id = resume.id

        resume_share = client.post(
            f"/api/v1/resumes/{resume_id}/shares",
            json={"recipient_user_id": member_user_id, "permission": "viewer"},
            headers=owner_headers,
        )
        assert resume_share.status_code == 201, f"resume share status={resume_share.status_code}: {resume_share.text}"
        shared_resume = client.get(
            f"/api/v1/shared/resumes/{resume_id}", headers=member_headers
        )
        assert shared_resume.status_code == 200 and shared_resume.json()["read_only"] is True, (
            f"shared resume read status={shared_resume.status_code}: {shared_resume.text}"
        )
        with api.SessionDB() as primary:
            assert_share_owner_fk_rejects(
                primary, api.ResumeShare, resume_share.json()["id"], member_user_id, user_id, "resume share"
            )
        revoke_resume = client.delete(
            f"/api/v1/resumes/{resume_id}/shares/{resume_share.json()['id']}",
            headers=owner_headers,
        )
        assert revoke_resume.status_code == 204, f"resume share revocation status={revoke_resume.status_code}"
        assert client.get(
            f"/api/v1/shared/resumes/{resume_id}", headers=member_headers
        ).status_code == 404, "revoked resume remained readable"

        created_session = client.post(
            "/api/v1/sessions",
            json={"title": "NOVA session share probe", "session_type": "meeting", "workspace_id": workspace_id},
            headers=owner_headers,
        )
        assert created_session.status_code == 201, f"session create status={created_session.status_code}: {created_session.text}"
        session_id = created_session.json()["id"]
        non_owner_meeting = client.post(
            "/api/v1/meetings/summarize",
            json={"session_id": session_id, "transcript": "A sufficiently long meeting transcript for authorization testing."},
            headers=member_headers,
        )
        assert non_owner_meeting.status_code == 404, (
            f"non-owner meeting analysis status={non_owner_meeting.status_code}: {non_owner_meeting.text}"
        )
        checks.append("shared-session recipients cannot overwrite owner meeting intelligence")
        with api.SessionDB() as primary:
            from sqlalchemy.exc import IntegrityError

            invalid_children = (
                (
                    api.MeetingInsight,
                    {"user_id": member_user_id, "session_id": session_id, "transcript": "forged owner"},
                    "meeting insight",
                ),
                (
                    api.MeetingActionItem,
                    {"user_id": member_user_id, "session_id": session_id, "task": "forged owner task"},
                    "meeting action item",
                ),
            )
            for model, values, label in invalid_children:
                try:
                    with primary.begin_nested():
                        primary.add(model(**values))
                        primary.flush()
                except IntegrityError:
                    continue
                raise AssertionError(f"database accepted a {label} owned by a different user")
        checks.append("meeting insight and action-item ownership follows the parent session")
        session_share = client.post(
            f"/api/v1/sessions/{session_id}/member-shares",
            json={"recipient_user_id": member_user_id, "permission": "viewer"},
            headers=owner_headers,
        )
        assert session_share.status_code == 201, f"session share status={session_share.status_code}: {session_share.text}"
        shared_session = client.get(
            f"/api/v1/shared/sessions/{session_id}", headers=member_headers
        )
        assert shared_session.status_code == 200 and shared_session.json()["read_only"] is True, (
            f"shared session read status={shared_session.status_code}: {shared_session.text}"
        )
        with api.SessionDB() as primary:
            assert_share_owner_fk_rejects(
                primary, api.SessionMemberShare, session_share.json()["id"], member_user_id, user_id, "session share"
            )
        revoke_session = client.delete(
            f"/api/v1/sessions/{session_id}/member-shares/{session_share.json()['id']}",
            headers=owner_headers,
        )
        assert revoke_session.status_code == 204, f"session share revocation status={revoke_session.status_code}"
        assert client.get(
            f"/api/v1/shared/sessions/{session_id}", headers=member_headers
        ).status_code == 404, "revoked session remained readable"
        checks.append("document, resume, and session share owner integrity, read-only access, and revocation")

        # Organization suspension cascades to workspace visibility. Reactivate
        # before exercising the narrower workspace role boundary.
        org_suspended = client.patch(
            f"/api/v1/organizations/{organization_id}/members/{member_user_id}",
            json={"status": "suspended"},
            headers=owner_headers,
        )
        assert org_suspended.status_code == 200, f"organization suspension status={org_suspended.status_code}: {org_suspended.text}"
        after_org_suspension = client.get("/api/v1/workspaces", headers=member_headers)
        assert after_org_suspension.status_code == 200 and all(
            item["id"] != workspace_id for item in after_org_suspension.json()
        ), "organization suspension did not remove workspace visibility"
        org_reactivated = client.patch(
            f"/api/v1/organizations/{organization_id}/members/{member_user_id}",
            json={"status": "active"},
            headers=owner_headers,
        )
        assert org_reactivated.status_code == 200, f"organization reactivation status={org_reactivated.status_code}: {org_reactivated.text}"

        viewer_role = client.patch(
            f"/api/v1/workspaces/{workspace_id}/members/{member_user_id}",
            json={"role": "viewer"},
            headers=owner_headers,
        )
        assert viewer_role.status_code == 200 and viewer_role.json()["role"] == "viewer", (
            f"viewer role update status={viewer_role.status_code}: {viewer_role.text}"
        )
        viewer_read = client.get(f"/api/v1/sessions?workspace_id={workspace_id}", headers=member_headers)
        assert viewer_read.status_code == 200, f"viewer read access status={viewer_read.status_code}"
        viewer_write = client.post(
            "/api/v1/sessions",
            json={"title": "Viewer write must be denied", "session_type": "general", "workspace_id": workspace_id},
            headers=member_headers,
        )
        assert viewer_write.status_code == 403, f"viewer write status={viewer_write.status_code}: {viewer_write.text}"

        suspended = client.delete(
            f"/api/v1/workspaces/{workspace_id}/members/{member_user_id}",
            headers=owner_headers,
        )
        assert suspended.status_code == 204, f"member suspension status={suspended.status_code}: {suspended.text}"
        after_suspension = client.get("/api/v1/workspaces", headers=member_headers)
        assert after_suspension.status_code == 200, f"suspended member workspace list status={after_suspension.status_code}"
        assert all(item["id"] != workspace_id for item in after_suspension.json()), "suspended member retained workspace visibility"
        revoked_read = client.get(f"/api/v1/sessions?workspace_id={workspace_id}", headers=member_headers)
        assert revoked_read.status_code == 404, "suspended member retained workspace-scoped session listing"
        assert client.get(f"/api/v1/sessions/{member_owned_session_id}", headers=member_headers).status_code == 404, (
            "suspended member retained direct access to an owned workspace session"
        )
        assert client.delete(f"/api/v1/sessions/{member_owned_session_id}", headers=member_headers).status_code == 404, (
            "suspended member could delete a workspace session after suspension"
        )
        checks.append("workspace suspension blocks session list, detail, and delete access")
        assert revoked_read.status_code in (403, 404), f"suspended member retained workspace read access: {revoked_read.status_code}"
        member_organizations = client.get("/api/v1/organizations", headers=member_headers)
        assert member_organizations.status_code == 200 and member_organizations.json() == [], "suspended member retained organization visibility"
        checks.append("organization suspension/reactivation, viewer read-only enforcement, and immediate workspace suspension revocation")

        print("PASS: PostgreSQL two-role HTTP authentication integration")
        for check in checks:
            print(f"- {check}")
        return 0
    except Exception as exc:
        print(f"FAIL: PostgreSQL HTTP authentication integration: {exc}")
        raise
    finally:
        if user_id is not None or member_user_id is not None or organization_id is not None:
            with api.SessionDB() as primary:
                # Remove the disposable tenant before its creator: workspaces.created_by_user_id
                # intentionally has a restrictive FK, so deleting the user first is invalid.
                if workspace_id is not None:
                    # Resource tables carry restrictive composite FKs to the
                    # creator's workspace membership. Remove resources first;
                    # their dependent chunks/messages/shares cascade in PostgreSQL.
                    primary.query(api.Document).filter(
                        api.Document.workspace_id == workspace_id
                    ).delete(synchronize_session=False)
                    primary.query(api.Resume).filter(
                        api.Resume.workspace_id == workspace_id
                    ).delete(synchronize_session=False)
                    primary.query(api.CopilotSession).filter(
                        api.CopilotSession.workspace_id == workspace_id
                    ).delete(synchronize_session=False)
                    primary.query(api.KnowledgeCollection).filter(
                        api.KnowledgeCollection.workspace_id == workspace_id
                    ).delete(synchronize_session=False)
                    primary.query(api.WorkspaceMembership).filter(
                        api.WorkspaceMembership.workspace_id == workspace_id
                    ).delete(synchronize_session=False)
                    primary.query(api.Workspace).filter(
                        api.Workspace.id == workspace_id
                    ).delete(synchronize_session=False)
                if foreign_workspace_id is not None:
                    primary.query(api.WorkspaceMembership).filter(
                        api.WorkspaceMembership.workspace_id == foreign_workspace_id
                    ).delete(synchronize_session=False)
                    primary.query(api.Workspace).filter(
                        api.Workspace.id == foreign_workspace_id
                    ).delete(synchronize_session=False)
                if foreign_organization_id is not None:
                    primary.query(api.OrganizationMembership).filter(
                        api.OrganizationMembership.organization_id == foreign_organization_id
                    ).delete(synchronize_session=False)
                    primary.query(api.Organization).filter(
                        api.Organization.id == foreign_organization_id
                    ).delete(synchronize_session=False)
                if organization_id is not None:
                    primary.query(api.OrganizationMembership).filter(
                        api.OrganizationMembership.organization_id == organization_id
                    ).delete(synchronize_session=False)
                    primary.query(api.Organization).filter(
                        api.Organization.id == organization_id
                    ).delete(synchronize_session=False)
                if member_user_id is not None:
                    primary.query(api.User).filter(api.User.id == member_user_id).delete(synchronize_session=False)
                if user_id is not None:
                    primary.query(api.User).filter(api.User.id == user_id).delete(synchronize_session=False)
                primary.commit()
        api.auth_engine.dispose()
        api.engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
