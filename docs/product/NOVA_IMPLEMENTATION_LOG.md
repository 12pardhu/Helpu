# NOVA Implementation Log

**Updated:** 2026-12-11  
**Repository:** `12pardhu/Helpu`  
**Branch:** `feat/commercial-copilot-blueprint`  
**Pull request:** https://github.com/12pardhu/Helpu/pull/18

## Completed in this implementation batch

- [x] Confirmed NOVA as the product name.
- [x] Rebranded the web landing page, web workspace, desktop renderer, desktop window title, API title and installer product name.
- [x] Preserved legacy Electron protocol, secure-storage filename and application ID for upgrade compatibility.
- [x] Removed audio-credit purchase actions from the NOVA launch UI.
- [x] Added a server-side `NOVA_PAYMENTS_ENABLED` feature gate. Checkout and Stripe webhook processing are rejected unless explicitly enabled; default is false.
- [x] Added `NOVA_PAYMENTS_ENABLED=false` to local environment example and Render Blueprint.
- [x] Added tests proving payment checkout/webhooks stay disabled even if Stripe credentials exist, while existing Stripe tests opt in explicitly.
- [x] Added append-only team audit event model and Alembic migration `0011_nova_team_audit`.
- [x] Recorded team creation, invite, join, document share/unshare, session share/unshare and collaboration event metadata.
- [x] Added owner/admin-only `GET /api/v1/teams/{team_id}/audit` endpoint with bounded pagination.
- [x] Added Team Audit Log UI to the Teams workspace and tests for audit visibility and role restrictions.
- [x] Added the product blueprint and implementation audit documents.

## Current status and release gates

| Area | Status |
|---|---|
| NOVA product branding in web and desktop | Implemented in feature branch; CI pending |
| Payments excluded by default | Implemented in feature branch; tests pending |
| Team audit API, persistence and UI | Implemented in feature branch; migration/tests pending |
| HuddleMate feature inventory | Documented baseline; parity validation ongoing |
| Existing Teams membership and shared-resource ACL | Existing foundation; full commercial authorization audit still required |
| Generalized tenant model for all personal/team data | Not complete; design and implementation required before claiming full multi-tenancy |
| Durable PostgreSQL in Render | Not configured/verified; current public beta is documented as ephemeral SQLite |
| Object storage and backup/restore | Not configured/verified |
| Live AI/STT/vision provider validation | Requires configured credentials and real provider smoke tests |
| Windows/macOS device runtime acceptance | Pending |
| CI on NOVA base implementation (run 489) | Passed all five jobs; subsequent authorization hardening commit awaits its own CI run |
| Production deployment | Not performed; Render auto-deploy remains disabled |
| Payments | Explicitly excluded; no checkout or payment webhook should be enabled |

## Next engineering sequence

1. Validate the latest WebSocket token-revocation hardening commit with a fresh CI run.
2. Complete and test the route-by-route authorization matrix for users, teams, shared documents, sessions, WebSockets, usage and artifacts.
3. Design and implement the generalized tenant/workspace boundary without breaking existing personal-account data.
5. Provision a dedicated Neon database only after checking existing resource ownership; never reuse another product's database.
6. Implement and test a reversible migration plan from the current SQLite schema to PostgreSQL, including backup and restore.
7. Add object storage, retention enforcement, verified deletion and operational telemetry.
8. Perform real provider and desktop-device acceptance tests.
9. Merge and deploy only after the release gates are green and the owner approves deployment.

## Safety notes

- No production code has been deployed from this branch.
- No Render secrets or production database settings have been changed.
- No paid infrastructure has been provisioned.
- No payment integration is active for the NOVA launch.
- A passing CI run is necessary but not sufficient for production readiness.


## CI observation

The first Phase 1 implementation run (GitHub Actions run 478) produced:
- Web build: passed.
- Desktop TypeScript/Vite build and Electron main/preload syntax: passed.
- Backend Python compilation and embedded-web JavaScript validation: passed.
- Alembic upgrade: failed because the legacy initial migration dynamically creates all current ORM tables, so the newly added audit table existed before revision 0011 attempted to create it.
- Windows installer and macOS package jobs were still running when inspected.

Revision 0011 has been corrected to inspect existing tables and indexes before creating them. A rerun against the corrected branch head is still required; do not treat this as a green CI result.


## Follow-up authorization review

- GitHub Actions run 489 on commit `f9454da1a2e2af7469e7006540c1ee3aba272709` passed all five jobs: backend (including Alembic upgrade, pytest and Docker build), web build, desktop build, Windows installer and macOS package.
- Added `docs/security/TENANT_ISOLATION_REVIEW.md` with the current ownership model, reviewed authorization surfaces, remaining verification and commercial multi-tenancy release controls.
- Hardened the transcription WebSocket to check JWT token version, matching HTTP authentication and team collaboration WebSocket behavior.
- Added a regression test for rejection of a stale/revoked transcription WebSocket token. This follow-up commit still needs a fresh CI result; do not merge until it passes.


## Organization/workspace foundation implementation (2026-12-11)

- Added `Organization`, `Workspace`, `OrganizationMembership` and `WorkspaceMembership` SQLAlchemy models with unique membership constraints and active-status fields.
- Added Alembic revision `0012_nova_workspaces`. It creates the tenant tables idempotently, adds nullable workspace ownership to sessions, knowledge collections, documents and resumes, and backfills one personal organization/workspace plus owner memberships for every existing user.
- New accounts receive a personal organization/workspace at registration. Existing users are backfilled by the migration; workspace resolution checks active organization and workspace membership on the server.
- Added APIs to list/create organizations, list/create workspaces, and add already-registered users to a workspace. Workspace member assignment requires both workspace and organization admin authority.
- Session, collection, document and resume creation can be associated with an authorized workspace. Workspace-aware list filters are available for sessions, collections, documents and resumes. Document-to-collection links are validated to remain in the same workspace.
- Added a web workspace selector, organization/workspace creation controls, and registered-user workspace membership controls.
- Added tests for personal workspace bootstrap, organization/workspace creation, membership assignment, resource workspace assignment and rejection of non-member access.
- Account creator foreign keys use `SET NULL` so account deletion does not fail solely because the user originally created an organization/workspace.

### Remaining tenant-security work (not complete)

- Workspace resource queries still retain the existing per-user ownership rule; the current change does **not** yet enable cross-user resource collaboration merely because users share a workspace. Existing explicit Teams sharing remains separate.
- Workspace filters are enforced on the new creation/listing paths but still need route-by-route coverage for every read/update/delete, AI retrieval, export, WebSocket, background job, analytics, cache and object-storage path.
- PostgreSQL RLS policies are not enabled. They require a transaction-scoped connection context and a dedicated test suite before activation.
- Workspace membership management currently adds registered users directly; invitation email, pending invitation lifecycle, removal/suspension, ownership transfer and role-change audit coverage remain to implement.
- Migration must be exercised against a Neon-like PostgreSQL staging database with pre/post row-count and ownership checks before production use.
- Do not enable Render auto-deploy or run the production migration until CI and staging migration validation pass.

## Workspace invitations and role enforcement (2026-12-11)

- Added WorkspaceInvite with hashed one-time tokens, invited email, assigned role, expiry, acceptance timestamp, revocation timestamp and inviter reference.
- Added Alembic revision 0013_workspace_invites with idempotent table creation and indexes. Corrected revision 0012's workspace creator foreign key to match the nullable SET NULL ORM model.
- Added admin-only APIs to create, list and revoke pending invitations, plus authenticated acceptance. Tokens are bound to the invited email, expire after seven days, can be revoked, and cannot be replayed.
- Invitations are emailed through the existing Resend adapter when configured. If email delivery is not configured or fails, the API returns a one-time token for the inviter to share securely.
- Web workspace controls now create invitations, show pending invitations for revocation, and accept invitation tokens from the emailed link after the invited user signs in.
- Workspace viewers are now explicitly read-only for session, knowledge collection, document and resume creation paths that resolve a workspace. Existing owner-scoped update/delete paths remain unchanged.
- Added regression coverage for wrong-email rejection, acceptance, replay protection, revocation, expiry and viewer write denial.

### Remaining authorization and product work

- Cross-user content visibility is still not enabled by workspace membership alone. Explicit resource-level sharing/ACLs must be implemented before shared workspaces can expose another member's sessions, documents or resumes.
- Workspace member removal/suspension, role changes, ownership transfer and workspace audit history remain.
- All workspace-aware update/delete, AI retrieval, export, WebSocket, background job, analytics, cache and object-storage paths still need route-by-route review.
- PostgreSQL RLS and Neon staging validation remain release gates. No production migration or deployment is authorized by this change.



## Workspace member administration and audit (2026-12-11)

- Added admin-only workspace member listing, role updates and soft suspension endpoints.
- Workspace owners cannot be demoted or removed through ordinary member administration; self-suspension is rejected. Admins cannot promote another member to admin.
- Suspending a non-owner also suspends their organization membership for the organization, revoking access to its workspaces. Reactivation restores organization membership.
- Added append-only workspace audit events and migration revision 0014 for membership additions, role/status changes, invitation creation/revocation and acceptance.
- Added admin-only workspace audit history API and web controls for member management and audit review.
- Corrected two test assertions to target the intended member rather than whichever membership row happened to be returned first.
- Added regression tests for member listing, role changes, suspension, audit history and owner/self-protection.
- These changes are on the feature branch and require the current CI run to pass. The API/UI do not implement ownership transfer; owner removal remains blocked.


## Explicit document sharing (2026-12-11)

- Added `DocumentShare` grants for explicit, read-only document access to an active member of the same workspace.
- Added migration revision 0015 with document, owner and recipient foreign keys, unique document/recipient grants and lookup indexes.
- Added APIs to create, list and revoke document shares; recipients can list and read documents explicitly shared with them.
- Sharing is denied for personal-workspace documents, non-members, inactive memberships, and self-sharing. The recipient must remain an active workspace and organization member at read time.
- Grants are read-only; owner mutation endpoints remain owner-scoped. Revocation immediately removes recipient access.
- Share and revoke actions are written to workspace audit history.
- Added regression coverage for implicit-access denial, recipient-only access, outsider denial, read-only response semantics and revocation.
- This is an API foundation; a polished sharing UI, document chunk/AI retrieval authorization integration, and PostgreSQL/Neon migration validation remain required before production use.

## Explicit document sharing and AI retrieval integration (2026-12-11)

- Added direct, read-only document sharing controls to the Knowledge Base UI. Workspace members can be selected by email; owners can inspect active grants and revoke access.
- Added a recipient-facing "Shared with me" section with refresh and read-only document preview.
- Connected both standard AI chat and streaming AI chat retrieval to the same server-side document authorization resolver. A requested document is included only when the current user owns it, has an active team document grant for the selected team, or has an active direct document share and remains an active workspace and organization member.
- Added a regression test proving that direct shares enable retrieval and revocation removes retrieval access.
- Payments remain disabled and excluded. No production deployment or database migration was performed.
- CI validation for the latest branch head is pending; the UI and backend changes are not considered release-ready until all required jobs pass.

## Resume and session member sharing (2026-12-11)

- Added explicit viewer-only member grants for resumes and Copilot sessions, separate from expiring public session links.
- Sharing is limited to team-workspace resources and active members of the same workspace and organization. Personal workspace resources and self-sharing are rejected.
- Added owner-only active grant listing and revocation endpoints; re-sharing after revocation reactivates the existing grant.
- Added recipient shared-resource list and read-only detail endpoints. Every read rechecks active workspace and organization membership, so suspension immediately blocks access.
- Added workspace audit events for share and revoke actions.
- Added migration \`0016_resource_member_shares\` for \`resume_shares\` and \`session_member_shares\`.
- Added Knowledge UI controls to share resumes and sessions with a workspace member by email, inspect/revoke active grants, and refresh/read received shared resources.
- Public session share links remain a separate feature with their existing expiry and revocation behavior.
- Payments remain excluded. No production migration or deployment was run. CI validation is pending.


## Direct-share reader UX (2026-12-11)

- Replaced browser alert popups for received shared resumes and sessions with a consistent in-app read-only viewer.
- The viewer clearly labels the content as shared/read-only, presents long content in a scrollable panel, and provides responsive mobile layout and close controls.
- The API remains the authorization boundary: the viewer fetches each resource through the recipient-specific shared-resource endpoint, so revocation or membership suspension is enforced at open time.
- No edit, re-share, or permission-escalation controls are exposed to recipients.
- GitHub Actions run 48689068789 on commit 3ecf1ff passed all five jobs: backend (compile, Alembic upgrade, pytest, Docker build), web build, desktop build, macOS package and Windows installer. The new viewer commits require their own CI run.


## Workspace governance manager (2026-12-11)

- Replaced prompt-only workspace member administration with an in-app governance panel.
- Added member directory with role selection and suspend/reactivate actions, pending invitation management with revoke controls, and recent audit activity.
- Added responsive layout and explicit owner protections in the interface; backend authorization remains authoritative.
- Aligned organization and workspace administrator grants during role updates because the existing admin authorization guard checks both membership records. Demotion returns the organization membership to the standard member role; suspension/reactivation updates both active-status records.
- Added regression coverage for owner protection, owner-only admin promotion, admin role management, and suspend/reactivate lifecycle.
- Validation for this change is pending on the latest GitHub Actions run; do not treat the earlier successful run as validation of these new changes.


## Organization member governance APIs (2026-12-11)

- Added an organization administrator authorization guard and an organization member directory endpoint.
- Added owner/admin-controlled organization membership role and status updates. Only organization owners can promote administrators; organization ownership and self-suspension are protected.
- Organization suspension/reactivation is propagated to the member's workspace memberships so access is revoked consistently across the organization's workspaces and can be restored by an authorized owner/admin.
- Organization membership changes are recorded in each affected workspace's append-only audit history.
- Added regression coverage for member listing, non-admin denial, owner-only administrator promotion, suspension/reactivation propagation, and owner protection.
- Added organization-member controls to the in-app governance panel, including organization role changes and organization-wide suspend/reactivate actions alongside the existing workspace member controls.
- Broader cross-organization tenant-isolation review remains follow-up work. No production deployment or migration was performed.


## Live transcription authorization parity (2026-12-11)

- Applied the deployment's `REQUIRE_EMAIL_VERIFICATION` policy to the transcription WebSocket handshake, matching the authenticated HTTP API behavior.
- Unverified accounts receive a clear authorization error and the socket is closed before audio provider setup or capture begins.
- Added a regression test for the unverified-account WebSocket path.
- No production configuration or deployment was changed.


## Cross-organization isolation regression coverage (2026-12-11)

- Added negative tests spanning two separately created organizations and workspaces.
- Verified guessed session, resume and document identifiers remain unreadable to a user outside the owning organization.
- Verified an administrator from one organization cannot administer another organization's workspace.
- Verified direct document sharing rejects a recipient who is not an active member of the resource's workspace.
- Verified AI document retrieval returns no private documents from another organization.
- Added the scope and limitations to `docs/security/TENANT_ISOLATION_REVIEW.md`.

This is application/API regression coverage, not PostgreSQL RLS certification or a complete audit of exports, WebSockets, workers, object storage, caches or telemetry. No production data, deployment, secrets or payments were changed.


## Live transcription workspace authorization (2026-12-11)

- The transcription WebSocket handshake now accepts an optional `workspace_id` while preserving legacy clients that do not send one.
- When a workspace is selected, the handshake resolves it through the active workspace and organization memberships before provider setup or audio processing.
- Viewer memberships are rejected because the stream is a write-capable collaboration operation.
- The WebSocket path now invokes the same session-retention enforcement used by authenticated HTTP requests after authentication and verification checks.
- Added regression coverage for cross-organization workspace access and viewer-role rejection.

Legacy `team_id` credit selection remains a separate, backward-compatible TeamMember authorization path; it is not treated as a Workspace identifier. Clients must send `workspace_id` to request workspace-scoped live transcription. No production deployment, database migration or payment setting was changed.


## Export isolation audit (2026-12-11)

- Confirmed meeting Markdown export filters by authenticated owner and meeting kind.
- Confirmed full-session JSON export filters by authenticated owner and does not implicitly export workspace peers' sessions or shared sessions.
- Added regression tests for guessed meeting export IDs and cross-user session export isolation.
- Reviewed the current application entrypoint for asynchronous job infrastructure; no Celery/RQ worker or queue-backed job path is configured there.
- Documented why ordinary foreign keys do not enforce resource-owner/workspace membership or same-tenant share invariants, and recorded PostgreSQL constraints/RLS as a separate migration workstream.

No production database migration, RLS policy, background queue, deployment or payment activation was introduced in this batch.


## Tenant integrity preflight tooling (2026-12-11)

- Added `scripts/tenant_integrity_preflight.py`, a read-only SQLAlchemy audit that can run against SQLite or PostgreSQL staging.
- Checks that each workspace-scoped resource owner has active workspace and organization membership.
- Checks active workspace memberships have a corresponding active organization membership.
- Checks document, resume and session share rows reference the actual resource owner and that recipients remain active members of the same workspace/organization.
- Checks meeting insight and action-item owner IDs agree with the owning session.
- Reports only counts and numeric sample IDs; it never prints document contents, resumes, transcripts, emails or tokens.
- PostgreSQL execution starts with a read-only transaction; SQLite uses query-only mode.
- Added SQLite regression tests for detected inconsistencies and gracefully skipped optional/missing tables.

This is preflight detection, not database enforcement. It does not create constraints or RLS policies, repair rows, or certify production data. Run it against a restored staging snapshot, resolve all findings, then design a separate PostgreSQL enforcement migration with explicit rollback and backup rehearsal.


## PostgreSQL tenant ownership constraints (2026-12-11)

- Added migration `0017_tenant_integrity_constraints`.
- On PostgreSQL, workspace-scoped resources must reference an active-or-existing membership row matching both `workspace_id` and `user_id`; membership status is intentionally not part of the foreign key, so suspension remains a separate authorization decision.
- Document, resume and session share owner IDs must match the referenced resource owner through composite foreign keys.
- Resource composite unique keys are created to support those foreign keys.
- Membership deletion is restricted while resources still reference the membership; use suspension/deactivation or reassign/archive resources first.
- The migration does not rewrite data. A failed preflight must be investigated before upgrade.
- Non-PostgreSQL dialects explicitly skip these database constraints; they retain application-layer checks.
- Updated the tenant-isolation review with staging, backup, downgrade and coverage limitations.

Not implemented in this batch: PostgreSQL RLS, recipient membership foreign keys, tenant integrity for all other child tables, or production migration execution. No production database, deployment, secrets or payments were changed.


## Transaction-local tenant context (2026-12-11)

- Added `helpu_services/tenant_context.py` with a PostgreSQL-only helper that sets `app.user_id` and `app.workspace_id` using transaction-local `set_config`.
- HTTP authentication binds the authenticated user to the current database transaction after token/email-verification checks.
- Live transcription WebSocket authentication does the same; when a workspace is selected, it binds that workspace after membership/write-role validation.
- SQLite remains unchanged through a no-op helper.
- Added unit tests for PostgreSQL settings, empty workspace context, and SQLite no-op behavior.
- Updated the security review to explicitly state that no RLS policies are enabled yet and list the prerequisites for safe activation.

This batch does not activate RLS or change production database policy. The context helper is preparatory plumbing; RLS remains a separate implementation and validation phase.


## Tenant context transaction lifecycle (2026-12-11)

- Context is now stored in request-scoped SQLAlchemy Session info and applied to the active PostgreSQL transaction.
- Added an `after_begin` listener to restore `app.user_id` and `app.workspace_id` after commits/rollbacks create a new transaction in the same Session.
- Expanded unit coverage for restoration and workspace clearing.
- Added `scripts/postgres_tenant_context_smoke.py` to verify context application, post-commit restoration, and no identity leakage into a fresh Session on a disposable PostgreSQL database.
- No RLS policy or production database setting was enabled. The PostgreSQL smoke test remains to be run against staging.


## PostgreSQL RLS readiness tooling (2026-12-11)

- Added `scripts/postgres_rls_inventory.py`, a read-only public-schema inventory of tenant-like columns, RLS enabled/FORCE flags, and policy counts.
- Added `scripts/postgres_tenant_context_smoke.py` for context transaction lifecycle checks on a disposable PostgreSQL database.
- Updated the security review with run instructions and the current validation limitation.
- RLS policies remain intentionally uninstalled: policy design must cover all table families, explicit share grants, service/worker access, and a restricted runtime role before enabling RLS.


## RLS runtime-role gate (2026-12-11)

- Added scripts/postgres_rls_role_preflight.py, a read-only staging check for the configured runtime role, superuser/BYPASSRLS attributes, table ownership, RLS enablement, and policy presence on the four primary resource tables.
- The gate intentionally fails until a separately reviewed policy migration and restricted runtime role are configured.
- No RLS policies, database roles, production settings, or production data were changed.


## RLS policy matrix and coverage guard (2026-12-11)

- Added docs/security/NOVA_RLS_POLICY_MATRIX.md covering all 35 SQLAlchemy model tables, intended owner/recipient/team/workspace/service access paths, child-resource inheritance, and rollout requirements.
- Added scripts/check_rls_policy_matrix.py and tests/test_rls_policy_matrix.py. The guard parses SQLAlchemy model declarations and fails if a table is missing from or stale in the security matrix.
- This is an inventory/documentation guard only. It does not install or validate PostgreSQL RLS policies. RLS remains disabled pending policy SQL, restricted-role integration tests, and staging validation.


## Expanded PostgreSQL relation inventory (2026-12-11)

- Expanded scripts/postgres_rls_inventory.py to enumerate ordinary tables, partitioned tables, views, materialized views, and foreign tables in public, including relation owner, tenant-like columns, RLS/FORCE flags, and policy counts.
- Catalog predicates explicitly cast PostgreSQL catalog types for safe array comparisons. The tool remains read-only.


## Tenant context input validation (2026-12-11)

- Hardened `set_tenant_context` to accept only positive integer user/workspace IDs; booleans, strings, zero, and negative values now raise `ValueError` before session context or SQL settings are modified.
- Added regression tests for invalid user and workspace identities. Existing SQLite no-op behavior and PostgreSQL transaction restoration behavior remain covered.
- This is defense-in-depth for future RLS context; it does not enable RLS or replace route-level authentication/workspace authorization.


## PostgreSQL RLS foundation milestone (2026-12-11)

- Added Alembic revision `0018_rls_context_helpers` with ordinary invoker SQL functions `public.nova_current_user_id()` and `public.nova_current_workspace_id()`. They parse only transaction-local settings, reject malformed/non-positive/out-of-range values as NULL, and do not query protected tables or bypass RLS.
- Moved tenant-context binding ahead of authenticated `users` row reads in the HTTP bearer dependency, live-transcription WebSocket, and legacy team-session WebSocket. Workspace transcription binds the workspace only after `resolve_workspace(..., write=True)` succeeds.
- Added AST regression tests for context-before-user-lookup ordering and static guardrails ensuring the helper migration does not create SECURITY DEFINER functions or enable/force RLS.
- Added `scripts/postgres_rls_context_smoke.py` and a disposable PostgreSQL 16 CI service. CI now upgrades the full Alembic chain against PostgreSQL and exercises malformed IDs, valid IDs, and transaction-local reset behavior.
- The migration is additive and reversible. No row policies are installed; RLS is not enabled. The smoke test is not a restricted-runtime-role tenant-isolation certification.
- Remaining blockers before any RLS policy rollout: pre-authentication and background-service access strategy; complete HTTP workspace context propagation; SQL-level audit of every protected query; policy coverage for all 35 model tables and legacy team/capability grants; restricted-role integration tests for read/write/revoke/suspend/expiry behavior; staging rehearsal and rollback.


## PostgreSQL migration-chain correction (2026-12-11)

- The new disposable PostgreSQL CI job exposed that the pre-existing Alembic revision identifier for migration 0017 exceeded Alembic's default 32-character `version_num` column.
- Shortened the revision identifier to `0017_tenant_integrity` and updated migration 0018's parent/revision identifiers (`0018_rls_ctx_helpers`). The migration filenames remain unchanged.
- Added `tests/test_alembic_revision_ids.py` to enforce the 32-character limit and uniqueness for all migration revision IDs.
- The initial PostgreSQL run failed at the Alembic version-row update before reaching migration 0018. It did not reach the helper smoke test. A fresh CI run is required to verify the correction.


## Restricted-role RLS policy probe (2026-12-11)

- Added `scripts/postgres_rls_policy_probe.py`, which creates a disposable temporary probe table, enables and forces RLS on that table only, and runs as a non-login restricted role.
- The probe verifies fail-closed behavior with absent/malformed context, owner-only row visibility, and `WITH CHECK` rejection of cross-tenant inserts and ownership reassignment.
- Added the probe to the PostgreSQL 16 CI job after the migration and context smoke steps. It is a representative policy harness; it does not install policies on NOVA application tables or certify every access path.


## Authorized workspace context binding (2026-12-11)

- Updated `resolve_workspace()` to bind the authenticated user and the workspace returned by validated membership lookups to the request-scoped SQLAlchemy session.
- Context is applied only after the organization membership, workspace membership, workspace status and viewer write-role checks succeed. The raw request workspace ID is never passed directly to the context setter.
- Existing HTTP routes that use `resolve_workspace()` now inherit the validated workspace context without each route reimplementing the binding sequence.
- Added AST regression tests in `tests/test_workspace_context_binding.py` to enforce the authorization-before-context ordering and the use of the resolved workspace ID.
- This remains groundwork, not RLS activation. Resource reads that occur before workspace resolution, authentication/account lifecycle paths, webhooks, workers, CLI commands and other service entry points still require explicit coverage. Application-table RLS remains disabled.


## Workspace administration and invitation context coverage (2026-12-11)

- Extended post-authorization tenant context binding to workspace admin checks, direct member addition, invitation creation/list/revocation, and invitation acceptance.
- Admin paths bind only after both active workspace and organization memberships are confirmed with an owner/admin role.
- Invitation acceptance binds the workspace only after token hash lookup, expiry/revocation state, invited-email match, and active workspace validation.
- Added `tests/test_workspace_admin_context_binding.py` to guard the authorization-before-context sequence.
- Authentication lifecycle paths remain deliberately unbound to end-user context until a separate least-privilege pre-authentication strategy is designed. No application-table RLS policies have been installed or enabled.


## Pre-authentication RLS design gate (2026-12-11)

- Audited the current authentication endpoints and documented the exact database access performed by registration, login, refresh, logout, password reset, email verification and the disabled Stripe webhook.
- Added a least-privilege design matrix to `docs/security/NOVA_RLS_POLICY_MATRIX.md`, including the registration tenant-bootstrap exception and the token-hash-based recovery/rotation flows.
- Confirmed that the application currently uses a shared SQLAlchemy engine/session factory; no separate authentication, webhook, worker or migration database roles have been provisioned.
- Kept application-table RLS disabled. A caller-supplied user/workspace ID is not an acceptable substitute for an authenticated context, and a broad BYPASSRLS role is not an acceptable default.
- Next design gate: choose and test the narrow pre-auth operation boundary before writing policies or changing runtime database roles.

## Authentication context binding hardening (2026-12-11)

- Registration binds the new principal after user creation and before account-owned records/workspace bootstrap.
- Login binds only after password verification; refresh binds after a valid refresh-token lookup and before loading the user; logout binds after resolving the token owner and before revocation.
- Added AST ordering regressions in `tests/test_auth_context_binding.py`.
- Updated the RLS policy matrix to explicitly retain pre-authentication lookups on a separate future authentication-role path. Initial email/password and refresh-token lookups are still pre-context and are not certified by this change.
- Validation: no GitHub Actions run or combined status was returned for the latest documentation commit at inspection time. Treat this batch as unvalidated until a PR workflow runs.
- No application-table RLS policies enabled; no deployment, production database, secret, or payment changes.

## Atomic refresh-token rotation (2026-12-11)

- Refresh-token lookup now uses `SELECT ... FOR UPDATE` to serialize concurrent rotations on PostgreSQL.
- `issue_refresh_token` accepts an opt-in deferred-commit flag; the refresh endpoint creates the replacement without committing independently, then commits old-token revocation and replacement-token insertion together.
- Existing registration/login call sites retain the default immediate-commit behavior.
- Added AST regression coverage in `tests/test_refresh_token_rotation.py` for row locking and deferred commit behavior.
- This prevents a successful refresh response from being issued before the rotation transaction commits. PostgreSQL concurrency behavior still needs a live disposable-DB integration test; the source-level test alone does not prove concurrent behavior.
- No production database or deployment changes; RLS remains disabled.

## Refresh rotation transaction boundary correction (2026-12-11)

- Follow-up review found `ensure_user_plan()` could commit internally while the refresh-token row lock was held, releasing the lock before old-token revocation and replacement-token insertion. That would have broken the intended atomic rotation guarantee for accounts missing a plan row.
- Added a `commit` option to `ensure_user_plan()` (default `true` for existing call sites); refresh now uses `commit=False`, so plan bootstrap, old-token revocation and replacement-token insertion are committed together.
- Added regression tests asserting refresh passes `commit=False` and the helper gates its commit.
- This is a source-level transaction-boundary regression check. A PostgreSQL concurrent replay integration test is still required before claiming race behavior is empirically verified.
- No production database or deployment changes; RLS remains disabled.

## PostgreSQL refresh-token concurrency probe (2026-12-11)

- Added `scripts/postgres_refresh_rotation_lock_probe.py`, which uses two independent PostgreSQL connections to verify that a competing `SELECT ... FOR UPDATE` cannot reuse a token after the first transaction commits revocation.
- Added the probe to the PostgreSQL 16 CI job after schema/context and synthetic RLS checks.
- This is a database lock-semantics probe using a uniquely named disposable table. It does not exercise FastAPI dependency/session lifecycle or prove the full refresh endpoint under concurrent HTTP requests.
- CI status for this new commit has not yet been returned; do not treat the probe as passed until GitHub Actions completes.

## One-time account-token consumption hardening (2026-12-11)

- Added PostgreSQL `SELECT FOR UPDATE` to the token lookup in password reset, JSON email verification, and email-verification link consumption. The token's `used` flag and the corresponding password/verification update remain in the same transaction and commit.
- Added AST regression coverage for all three consumers.
- Added `scripts/postgres_account_token_lock_probe.py` and wired it into the disposable PostgreSQL CI job. The probe verifies row-lock serialization for a synthetic one-time token table.
- Scope note: the probe tests PostgreSQL locking semantics, not the full HTTP handlers. Email-based user discovery still occurs before token validation; a separate narrowly privileged pre-authentication database path is required before application-table RLS can be enabled.
- No production database, deployment, secrets, or RLS settings changed.

## Secret-first account-token validation and password-reset session revocation (2026-12-11)

- Password reset and both email-verification consumers now locate the one-time token by its SHA-256 token hash and purpose under `SELECT FOR UPDATE`, then load the account using the token row's `user_id`. The submitted email is checked against the resolved account only after the secret has identified its owner.
- This removes the prior account-email lookup as the first identity selector in token-consumption endpoints. It does not remove the need for a narrowly privileged pre-authentication token-lookup path before RLS.
- Password reset now increments `users.token_version` and revokes all existing refresh tokens in the same transaction as the password update and token consumption. Existing access JWTs fail token-version validation; refresh sessions are invalidated.
- Added source-level regression tests for secret-first lookup, token-row locking, and session invalidation.
- CI execution remains pending; no production database, deployment, secret, or RLS changes were made.

## Account-recovery abuse throttling (2026-12-11)

- Added a dedicated 15-minute recovery limiter on password-reset and email-verification request endpoints. Each request is checked against both a per-account bucket (HMAC-SHA256 of normalized email; raw email is never placed in the limiter key) and a per-IP bucket.
- Limits are five requests per account/purpose and twenty requests per IP/purpose per 15 minutes. The limiter runs before account lookup and returns HTTP 429 with `Retry-After` when exceeded. The existing broad API limiter remains in place as a separate layer.
- Added AST regression checks for endpoint ordering and privacy-safe identity keys, plus deterministic `RateLimitStore` window/limit tests.
- Limiter is process-local, like the existing general limiter. It is not a cross-instance quota; a shared Redis/Valkey implementation is required before relying on global production limits across multiple app instances. No database, deployment, or secrets were changed.

## Shared Redis/Valkey rate limiting (2026-12-11)

- Added an atomic Redis sorted-set sliding-window backend using a Lua script. It prunes expired entries, checks the current count, inserts an accepted request, and refreshes key expiry in one Redis operation.
- `REDIS_URL` selects the shared backend for both the general API limiter and account-recovery limiter. When unset, the existing bounded process-local limiter remains the development/single-instance fallback.
- Redis client connection and socket timeouts are set to two seconds. If shared storage is configured but unavailable, API middleware and recovery endpoints return HTTP 503 rather than silently falling back to per-process counters.
- Client IPs and recovery email identities are HMAC-SHA256 keyed before becoming Redis keys. The Redis URL must be supplied as a secret in the hosting environment; no connection string is committed and no Render service or database was changed.
- Added tests for backend selection, atomic Lua invocation arguments, and sliding-window store behavior. CI execution is still required to validate the full suite.

## Pre-authentication PostgreSQL role readiness (2026-12-11)

- Added a read-only `scripts/postgres_auth_role_preflight.py` that checks a proposed authentication role is distinct from the migration role, LOGIN-capable, not SUPERUSER/BYPASSRLS, not a member of the migration role, and does not own public relations.
- The checker verifies database/schema access, narrowly scoped privileges for `users`, `account_tokens`, `refresh_tokens`, and `email_status`, token sequence usage, and rejects table-wide UPDATE on `users` in favor of column-level updates to `password` and `token_version`.
- PostgreSQL CI now creates a disposable `nova_auth_runtime` role with fixture grants and runs the preflight. Added static regression tests for the checker’s fail-closed/read-only design.
- Important boundary: FastAPI still uses the single `DATABASE_URL` / `SessionDB`; no separate authentication connection is wired. The CI role fixture proves grant checks only and is not production role configuration or RLS certification. No production permissions, schema, secrets, or Render settings changed.


## Pre-authentication database role: column-level read boundary (2026-12-11)

- Tightened the read-only PostgreSQL auth-role preflight to reject table-wide `SELECT` on `users`; the role must receive column-level reads only for `id`, `email`, `name`, `password` and `token_version`.
- Kept password and token-version writes column-scoped and rejected unexpected table-level write/DDL-related privileges on `users` and `CREATE` on the public schema.
- Updated the disposable PostgreSQL CI fixture to use the narrow column grants.
- This does not wire a dedicated auth engine into FastAPI and does not change any production grants, database schema, secrets or Render settings. Runtime role separation remains an explicit release gate.


## Authentication role: token-table column grants (2026-12-11)

- Replaced table-wide grants on `account_tokens`, `refresh_tokens` and `email_status` in the PostgreSQL CI fixture with explicit column-level SELECT/INSERT/UPDATE grants.
- Extended the read-only preflight to require the exact columns used by ORM entity reads and inserts, including Python-defaulted timestamps, and to reject broad table grants and unrelated table privileges.
- Kept user reads limited to identity/password-validation fields and updates limited to password/token-version.
- No production grants, database schema, application connection wiring, secrets or Render settings were changed. A dedicated FastAPI auth session remains a separate implementation/release gate.


## Dedicated authentication session: first runtime slice (2026-12-11)

- Added optional `NOVA_AUTH_DATABASE_URL`, a separate SQLAlchemy engine and `AuthSessionDB` factory. The URL must differ from `DATABASE_URL`; a configured connection never silently falls back.
- Routed login, refresh, logout, password-reset request/consumption and email-verification request/consumption through `auth_db` when configured.
- Kept registration and authenticated product/API operations on the primary DB because account provisioning and plan/workspace operations exceed the narrow auth role. Login/refresh no longer bootstrap plans; the first authenticated primary-session request does that.
- Added AST regression tests for dependency routing and documented the shared-session compatibility fallback. No Render secrets, production credentials, grants, schema or deployment were changed.


### Dedicated authentication-role runtime probe

Added `scripts/postgres_auth_role_integration.py` and a PostgreSQL CI step that connects through the restricted `nova_auth_runtime` role using a separate `NOVA_AUTH_DATABASE_URL`. The probe seeds a disposable user with the primary connection, then verifies account lookup, refresh-token creation/rotation, reset-token consumption, credential updates, and email-verification state writes through the dedicated restricted connection. It also asserts that billing-plan/tenant-control reads and unauthorized email/token mutations fail, and cleans up its disposable user. This validates database privilege boundaries only; HTTP auth-flow testing is now included in CI; staging connection configuration and production role grants remain separate release gates.


When configured, application startup now requires `NOVA_AUTH_RUNTIME_ROLE`, requires PostgreSQL, checks the connected auth role matches the expected role, confirms it differs from the primary role, and rejects superuser/BYPASSRLS credentials. The startup check does not provision grants or certify all object privileges; the CI/staging preflight remains required.


A separate FastAPI TestClient suite now runs with the application configured for two PostgreSQL credentials: primary-role registration-independent fixtures and the restricted authentication role. It covers incorrect passwords, the unverified-account gate, refresh rotation/replay, logout revocation, password-reset ownership/replay/session invalidation, email-verification ownership/replay, and restored access after verification. It also races independent HTTP clients against the same refresh token and password-reset token, requiring one successful consumer and one rejection for each. The disposable user is deleted during cleanup; no SMTP or external service is used. The same suite also checks generic password-reset and verification responses for known versus unknown emails, rejects expired reset/verification/refresh tokens and tampered access JWTs, compares login responses for known versus unknown accounts, and verifies that suspending a workspace member removes both workspace and organization visibility on subsequent API requests.


## PostgreSQL HTTP integration fixture teardown correction (2026-12-11)

- The latest disposable PostgreSQL run passed the schema upgrade, RLS context helper, synthetic restricted-role policy probe, refresh/token lock probes, auth-role preflight, and dedicated auth-role integration steps. The FastAPI HTTP lifecycle suite reached its final cleanup and failed because its temporary workspace still referenced the fixture owner through the intentional restrictive `workspaces.created_by_user_id` foreign key.
- Corrected teardown to delete the temporary workspace membership and workspace, then organization membership and organization, before deleting the disposable member and owner accounts. The fixture now records organization/workspace IDs immediately after creation so partial setup can also be cleaned safely.
- This preserves restrictive tenant foreign keys and improves test isolation; no production data, permissions, schema, secrets, or deployment settings were changed. A fresh CI run is required before treating the fix as verified.


## Tenant lifecycle and resource-share HTTP integration expansion (2026-12-11)

- Expanded the disposable PostgreSQL FastAPI integration suite beyond membership listing and suspension. It now creates a real workspace document, grants a viewer share, verifies recipient listing and read-only retrieval, revokes the share, and asserts the document disappears from the shared list and direct shared-read endpoint immediately.
- Added organization-member suspension/reactivation coverage and verifies that organization suspension removes workspace visibility before reactivation restores it.
- Added viewer-role authorization checks: viewer can read workspace sessions but receives HTTP 403 when attempting to create a workspace session.
- Added a post-suspension resource read check to ensure a suspended member cannot continue querying the workspace through the sessions API.
- Corrected fixture teardown order so the disposable workspace and organization are removed before their creator user, preserving the restrictive creator foreign key.
- These are disposable PostgreSQL/HTTP integration checks. Their results remain pending until the workflow for the final commit completes. No application-table RLS policies have been enabled, and no production data, grants, secrets, or hosting configuration have been changed.


## Cross-tenant workspace IDOR regression coverage (2026-12-11)

- Added a second disposable organization and workspace to the PostgreSQL HTTP fixture. The existing member belongs only to the first organization; the fixture owner has explicit membership in both.
- The member now attempts to list sessions using the foreign workspace ID and must receive HTTP 404. This exercises the actual authenticated API resolver rather than only testing ORM-level filters.
- Extended fixture cleanup to remove the second workspace, its memberships, and its organization before deleting the creator account.
- The check is intentionally deny-by-default and does not enable application-table RLS policies. CI must pass on the final branch head before this coverage is considered verified.


## PostgreSQL HTTP fixture token lifecycle correction (2026-12-11)

- The latest disposable PostgreSQL HTTP integration run exposed a detached SQLAlchemy ORM instance in the test harness: the member JWT was generated after the fixture session had closed.
- The test now generates and stores the member JWT while the member ORM instance is still attached to its primary database session. This changes only test-fixture lifetime handling; application authentication behavior is unchanged.
- The same integration suite now also includes a second organization/workspace and verifies that a member cannot use its foreign workspace ID to list sessions (expected HTTP 404).


## Organization-state and share-owner authorization hardening (2026-12-11)

- Workspace resolution now requires the organization to be active, not just the workspace and both membership rows. The implicit personal-workspace resolver also checks active organization membership and active organization/workspace state before binding tenant context.
- Document, resume, and session member-share creation now requires the recipient's organization to be active.
- Shared document, resume, and member-shared session list/read queries now enforce active organization state and verify that the grant's recorded owner matches the actual resource owner. AI document-context retrieval applies the same document-share integrity predicate.
- Expanded the PostgreSQL HTTP lifecycle suite to suspend an organization while its workspace and membership remain active, verify the shared document disappears and becomes unreadable immediately, then restore it. The suite also corrupts a disposable share's owner reference and verifies the recipient receives 404 before restoring the fixture for normal revocation coverage.
- Updated the RLS policy matrix to record these additional application-level invariants. Application-table RLS remains disabled; no production schema, permissions, secrets, data, or deployment settings were changed.
- CI verification is pending for the final branch head.


## Shared resume and session authorization regression expansion (2026-12-11)

- Extended the PostgreSQL HTTP integration fixture to create and share a workspace resume and a workspace session with a second active member.
- Verifies recipients can read each resource through its dedicated shared endpoint in read-only mode, then verifies a deliberately mismatched grant-owner ID cannot authorize access (HTTP 404).
- Restores each disposable grant and verifies explicit revocation immediately removes direct shared-resource access.
- Together with the document checks, the integration suite now covers the owner/resource binding and revocation lifecycle across all three member-shared resource types: documents, resumes, and sessions.


## PostgreSQL share-integrity fixture correction (2026-12-11)

- The first CI execution of the expanded share tests confirmed that migration 0017's composite foreign keys reject mismatched owner_user_id values for documents, resumes, and sessions. The original test attempted to persist invalid owner IDs, so PostgreSQL correctly rejected the update before the API could be queried.
- Reworked the tests to use savepoints and assert that each invalid owner reassignment raises an integrity error while the original owner value remains unchanged. This directly tests the database invariant without weakening it.
- Corrected fixture cleanup to delete workspace-scoped documents, resumes, sessions, and knowledge collections before deleting the creator's workspace membership, as required by the restrictive composite workspace-owner foreign keys.
- CI had already confirmed that the web and desktop builds passed; the PostgreSQL HTTP job failed only during this test-fixture path. The corrected integration run is pending.


## Knowledge collection and document-chunk isolation (2026-12-11)

- Added PostgreSQL migration `0019_knowledge_child_integrity`, chained after migration 0018. It preflights existing data and fails without repair if document chunks have a different owner from their parent document or a document links to another user's collection. It then enforces composite owner relationships for chunks and collection links.
- Knowledge collection listing is now owner-private and excludes suspended/inactive workspaces and organizations. Rename/delete validates active workspace membership before mutation. AI collection selection verifies active workspace membership and scopes documents to the same owner and workspace.
- Document listing, collection moves, deletion and reindexing now require active workspace membership for workspace-bound documents. Legacy unscoped documents remain owner-only.
- Both standard and streaming AI retrieval now join document chunks to their parent documents and require matching owner IDs, preventing chunk rows from being retrieved solely by an authorized document ID.
- Extended the read-only tenant preflight with document-chunk and document-collection owner mismatch checks. Expanded PostgreSQL HTTP integration coverage for private collections within a shared workspace, cross-owner collection assignment rejection at API and database levels, mismatched chunk insertion rejection, and visibility loss when an organization is suspended.
- No production database migration, deployment, data, grants, or secrets were changed. Migration 0019 will be exercised by CI against its disposable PostgreSQL database.


### Deferred constraint integration-test adjustment

- The first PostgreSQL run confirmed the new migration applies and backend tests pass, but the negative collection-owner test initially released a savepoint without forcing the deliberately deferred FK. PostgreSQL correctly postponed validation until the outer transaction commit. The test now executes `SET CONSTRAINTS fk_documents_collection_owner IMMEDIATE` inside the savepoint so the expected rejection is observed within the test. This preserves deferred behavior for multi-table account deletion and does not weaken the constraint.


## Meeting intelligence child ownership (2026-12-11)

- Added PostgreSQL migration `0020_session_child_integrity` to bind meeting insights and action items to the actual owner of their parent copilot session through composite foreign keys.
- The migration checks existing child rows before adding constraints and fails without rewriting inconsistent data. Deletes cascade with the parent session.
- Expanded the PostgreSQL HTTP integration fixture to verify that a different user's meeting insight or action item cannot be attached to the owner's session.
- Messages have no independent user_id column and continue to inherit access through their parent session relationship.


## Session authorization sweep completion (2026-12-11)

- Extended active workspace membership enforcement to session rename, public/member share management, team-share creation, and account session export, in addition to list/detail/delete and AI/session resolver paths.
- The PostgreSQL integration suite now attempts meeting summarization both before and after a valid read-only member share; both non-owner attempts must be denied, including a recipient with an active share grant.


## Commercial entitlement and platform operations batch (2026-12-11)

- Replaced placeholder subscription plan limits with a single plan catalogue sourced from the same configurable audio-minute and AI-request allowance functions used by quota enforcement. The public plan endpoint now exposes actual limits and paid-plan availability instead of returning null limits.
- Subscription status now returns the authenticated user's live AI/audio quota snapshots and accurately reflects whether the complete Stripe configuration is enabled; it no longer hardcodes payment configuration to false.
- Expanded platform-admin overview with aggregate organization/workspace counts, plan distribution, daily signups for the last 30 days, and usage categories for the last 7 days. The response contains aggregate metadata only and does not expose customer prompts, transcripts, or document contents.
- Added tests for default and environment-overridden plan limits, paid-plan availability, subscription entitlement reporting, and payments remaining disabled by default.
- No payment activation, production secret changes, production database changes, or deployment actions were performed.


## Analytics accuracy and entitlement visibility (2026-12-11)

- Reworked user analytics to calculate all-time request and token totals from database aggregates rather than truncating totals to the latest 500 records.
- Daily activity is now a 30-day window, monthly activity is derived consistently from that window, and recent activity is separately capped at 20 events.
- Session totals now apply the same active workspace/organization membership filter as session listing.
- Added live AI/audio quota snapshots to analytics so usage dashboards can show remaining entitlements without duplicating quota logic.
- Expanded API regression assertions for the analytics activity window and quota payload.


## Notification preference implementation batch

- [x] Added account-level preferences for optional workspace activity updates and product announcements.
- [x] Kept essential account-security notices outside the optional toggles.
- [x] Validated notification keys and strict boolean values server-side; unknown keys and malformed values are rejected.
- [x] Persisted preferences through the existing settings record without a schema migration.
- [x] Added web settings controls and regression tests for defaults, persistence, invalid values and unsupported keys.
- [ ] Notification delivery channels and event-triggered email/in-app dispatch remain a separate implementation task; these controls store user preferences and do not claim delivery is active.


## NOVA five-phase HuddleMate feature-parity programme (2026-12-11)

- Confirmed the target is broad feature parity with HuddleMate's publicly advertised product capabilities, not a minimal inspiration-only scope.
- Created `docs/product/NOVA_FEATURE_PARITY_PROGRAMME.md` with the five delivery phases, existing implementation reuse, remaining engineering gaps, external configuration gates, and release completion rules.
- Updated the parity inventory to point at the NOVA programme and distinguish implementation from live-provider/platform verification.
- Investigated the latest CI failure: 156 backend tests passed; one quota API test failed before exercising quota behavior because registration did not return an access token. The suite's shared authentication limiter can be exhausted by preceding tests from the same test IP.
- Isolated the quota test by setting a high test-only authentication limit and explicitly disabling email-verification gating; added an assertion that surfaces the registration response if setup fails.
- No production deployment, payment activation, production database change, secret/grant change, or application-table RLS enablement was performed.


## Coordinated all-phase implementation batch (2026-12-11)

- Added user-scoped in-app notification inbox endpoints: list, unread-only filtering, unread count, mark one read, and mark all read.
- Added a bounded notification persistence helper using existing per-user settings JSON (last 100 events; no database migration required).
- Optional workspace/product events respect notification preferences; essential security category is not suppressed by those optional preference toggles.
- Added API tests for user isolation, read state and preference suppression.
- Workspace invitation delivery continues to use the existing Resend adapter when configured; no provider secrets were added or modified.
- Updated feature-parity programme with actual implementation status and remaining release gates.
- Still pending: event producer wiring across every workflow, browser/desktop UI for inbox, provider-backed smoke tests, real-device checks, full CI and release acceptance.


## Notification delivery wiring (2026-12-11)

- Connected workspace invitation creation to the registered invitee's in-app inbox and invitation acceptance to the inviter's inbox.
- Connected team invitation creation/acceptance to registered invitee/owner inboxes.
- Connected direct resume and session sharing to recipient inboxes after the share grant is committed.
- Added an end-to-end API test proving a registered workspace invitee receives the invitation notification.
- Corrected the collaboration integration-test helper to clear its in-memory rate-limit bucket before creating each isolated test account. The prior CI failures were test-suite cross-contamination from reusing one ASGI client IP across many test cases; production rate limiting remains unchanged.
- Email delivery remains dependent on configured Resend credentials; this batch adds in-app event producers, not a claim of complete email notification coverage.



## Collaboration notification coverage expansion (2026-12-11)

- Added in-app notifications when a workspace administrator changes a member's role and when workspace access is suspended.
- Added team-wide in-app notifications for document and session sharing, plus access removal events. Notifications are sent to active team members other than the actor and continue to respect each recipient's workspace-activity preference.
- Added API regression coverage for workspace role-change notification delivery and team document/session share notifications.
- Notification delivery remains in-app for these events; no email-provider configuration or production settings were changed.
- Verified the previous branch head `164d25415a8b20b85b996273596f574e6149d141` passed GitHub Actions run `48793855012`; this new batch requires its own CI run.


## Account experience and UI refinement (2026-12-11)

- Expanded the Plans page into a subscription and usage dashboard backed by the existing subscription, usage, billing overview, and credit APIs.
- Added visual progress meters for AI requests and audio minutes, personal audio credit balance, team credit pools, plan availability labels, billing-provider state, and a clear payments-disabled launch notice.
- Added a notification unread-count indicator to the Settings navigation item.
- Added responsive styles for desktop, tablet, and mobile and light-theme overrides. No checkout, payment or production configuration was enabled.
- This UI batch is committed for CI validation; it is not marked release-ready until the web and full CI checks pass.
