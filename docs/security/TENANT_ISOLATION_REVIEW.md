# NOVA Tenant Isolation and Authorization Review

**Branch:** `feat/commercial-copilot-blueprint`  
**Status:** In progress — this is an engineering review, not a certification of full multi-tenancy.

## Current isolation model

NOVA currently uses per-user ownership as the primary data boundary. Personal sessions, collections, documents, resumes, settings, usage and related records carry a `user_id`; handlers generally scope lookups and lists to the authenticated user. Team collaboration is an explicit sharing layer over personal documents and sessions, using active team membership plus resource-share records.

This is a useful single-account and shared-team foundation, but it is not yet a generalized tenant/workspace architecture. There is no first-class organization/workspace tenant key consistently carried by every domain record, and database-enforced row-level security is not configured.

## Reviewed authorization surfaces

| Surface | Current guard | Remaining verification |
|---|---|---|
| Authentication | Signed access token, expiry and token-version check in HTTP auth dependency | Refresh rotation, concurrent revocation and device/session policy |
| Personal sessions | Owner-scoped reads, updates and deletes | Audit every session-related endpoint and exports |
| Collections/documents/chunks | User-scoped ownership checks; collection ownership checked on assignment | Search/retrieval query audit, background tasks and deletion cascades |
| Resumes | User ownership checks on resource endpoints | Analyze/edit/delete and export negative tests |
| Meeting intelligence/actions | Session and user IDs used in data model | Verify every action/insight query uses both owner and session scope |
| Team membership | Active membership required for team routes | Role matrix and membership-change race tests |
| Shared documents | Explicit team-document share row; member must be active | Verify viewer/member/admin share and revoke policy |
| Shared sessions | Explicit team-session share row and viewer/editor role | Verify all API and WebSocket operations after revocation |
| Team audit | Active membership plus owner/admin role; team-scoped pagination | Retention, export controls and tamper-evidence requirements |
| Transcription WebSocket | Signed token checked before provider use; now also checks token version | Add integration coverage for expired tokens and invalid team credit scope |
| Team collaboration WebSocket | Signed token, token-version check, active membership and explicit session share | Verify live disconnect/revocation and room cleanup under concurrency |
| Screen analysis | Authenticated user; optional session checked by shared-session access helper; team membership checked | Ensure team session access is required for all team context paths |
| Usage and billing | Usage keyed to user; team credits keyed to team | Payments remain disabled; audit aggregation and cross-team accounting |
| Admin endpoints | Super-admin/email allowlist checks in selected handlers | Centralize admin authorization and test all admin routes |

## Security fix in this batch

The transcription WebSocket previously validated the JWT signature and expiry but did not compare the token's `ver` claim with the user's current `token_version`. That meant a token revoked by account security actions could remain usable on this WebSocket until expiry. The handler now performs the same token-version comparison as the HTTP authentication dependency and the team collaboration WebSocket.

A regression test was added to increment a user's token version and verify that the stale token is rejected during the WebSocket handshake.

## Required next controls before commercial multi-tenancy

1. Define first-class `Organization` and `Workspace` entities, membership roles, active workspace selection and ownership-transfer semantics.
2. Decide whether users may belong to multiple customer organizations and how personal data is migrated or kept separate.
3. Add tenant/workspace ownership to every tenant-scoped table, including sessions, messages (through session), meeting insights/actions, documents/chunks, resumes, settings, usage, artifacts, team shares, audit events and background-job payloads.
4. Enforce tenant scope in a centralized authorization/data-access layer. Do not trust client-supplied tenant IDs; derive active tenant access from authenticated membership.
5. Add PostgreSQL row-level security only after application-level scope and connection-pool/session context are designed and tested together.
6. Add cross-tenant negative tests for every resource family and every read/write/export/delete path. Include WebSocket, shared links, AI retrieval and background jobs.
7. Add migration preflight, data backfill, duplicate/orphan detection, rollback plan and restore rehearsal before production migration.
8. Review object storage keys, signed URLs, logs, telemetry, caches and embeddings for tenant identifiers and isolation.

## Release rule

Do not describe NOVA as production-ready multi-tenant SaaS until the tenant model, migration, authorization matrix, cross-tenant tests, PostgreSQL policy, backup/restore and operational controls have all passed. Keep payments disabled. Do not deploy or mutate production infrastructure as part of this review.


## Cross-organization regression coverage

The collaboration test suite now includes a negative isolation scenario spanning two independently created organizations. It verifies that a user from another organization cannot read guessed session, resume or document IDs, cannot use a foreign workspace as their active query scope, cannot obtain shared-resource access without an explicit same-workspace grant, and receives no AI-retrieval documents for another tenant's private document. Organization membership administration remains restricted to organization administrators.

These are API/application-layer regression tests; they do not establish PostgreSQL RLS or certify every export, WebSocket, background-job, cache or storage path. Those surfaces remain separate release gates.


## Export and asynchronous processing review (2026-12-11)

- Reviewed the meeting Markdown export and full-session JSON export routes.
- Both currently scope queries to the authenticated owner's `user_id`; workspace membership or a guessed resource ID does not grant export access.
- Added regression tests confirming another account receives no sessions and receives a not-found response for a guessed meeting export ID.
- Repository inspection found no configured Celery/RQ/worker queue or dedicated background-job execution path in the current application entrypoint. This is a codebase observation, not proof that external infrastructure has no jobs.
- Document and resume downloads are not currently exposed as separate export endpoints in the inspected API routes. Existing shared-resource readers remain explicit viewer-only APIs.

### Remaining database isolation work

The current tenancy model uses nullable `workspace_id` foreign keys on legacy resource tables and application-level membership checks. Standard foreign keys ensure a workspace exists but do not ensure that the resource's `user_id` is a member of that workspace, nor that a share's owner/recipient belong to the same organization. Those are cross-table invariants and need a deliberate PostgreSQL migration strategy (composite keys/foreign keys or carefully validated triggers) after checking existing production data.

No PostgreSQL RLS policies, tenant composite constraints, production migrations, queue infrastructure or deployment changes are claimed by this review. Migration 0012 backfills personal workspaces; later migrations add sharing tables. Production database changes remain out of scope pending a separate staging rehearsal and backup/rollback plan.


## PostgreSQL integrity migration 0017

Migration `0017_tenant_integrity_constraints` adds database-level ownership checks on PostgreSQL:

- A non-null resource `workspace_id` and its `user_id` must match a row in `workspace_memberships(workspace_id, user_id)`.
- A share's `owner_user_id` must match the `user_id` of its referenced document, resume or session.
- Composite unique keys on resource `(id, user_id)` support the ownership foreign keys.
- Workspace membership deletion is restricted while owned workspace resources still reference that membership; deactivate membership rather than deleting it until resources are reassigned or archived.
- Share rows cascade with their owning resource.

The migration is deliberately PostgreSQL-only. Other dialects print a skip notice and continue without database enforcement. It does not add RLS and does not enforce that share recipients remain active members; recipient authorization is still checked by the application and preflight scanner. It also does not cover every tenant-bearing table, object storage, caches, embeddings or telemetry.

**Before applying:** restore a staging backup, run `scripts/tenant_integrity_preflight.py`, resolve every failed check, rehearse upgrade and downgrade, and verify all application flows that remove memberships. The migration does not repair inconsistent records. Do not run it against production without a separate approved backup/rollback and maintenance plan.


## Transaction-local principal context groundwork

The application now sets PostgreSQL transaction-local settings after successful HTTP or WebSocket authentication:

- `app.user_id` is the authenticated user ID.
- `app.workspace_id` is the selected workspace ID, or an empty setting when no workspace is selected.
- The settings use PostgreSQL `set_config(..., true)`, so they are local to the current transaction and do not intentionally persist when a pooled connection is reused.
- SQLite is a no-op and retains existing application-layer authorization.

This is groundwork only. **No RLS policies are enabled by this change.** Before enabling RLS, every route, background task, migration, websocket, and internal service query must be classified; shared-resource policies must preserve explicit grants; unauthenticated registration/login paths must be handled; and tests must run under a non-owner, non-BYPASSRLS database role. PostgreSQL superusers, table owners (unless FORCE ROW LEVEL SECURITY is applied), and BYPASSRLS roles can bypass policies. Do not treat transaction context alone as tenant isolation.


## Transaction-boundary context restoration

The PostgreSQL context helper now stores the authenticated principal in the request-scoped SQLAlchemy Session and reapplies it on every subsequent transaction begin. This matters because a route may commit and then issue another query: PostgreSQL transaction-local settings are cleared at commit, so a one-time setup call would otherwise leave later work without context. The Session event listener restores the context for later transactions; a fresh Session has no principal context.

A disposable-database smoke check is available at `scripts/postgres_tenant_context_smoke.py`. It verifies initial context, restoration after commit, and absence of context in a fresh Session. It performs no schema or application-data writes. It has not been run against a live PostgreSQL database in this implementation batch.

This remains preparatory plumbing. RLS policies are still not installed or enabled.


## PostgreSQL RLS inventory tooling

Added `scripts/postgres_rls_inventory.py`, a read-only staging audit that enumerates public tables, flags common tenant/owner columns (`user_id`, `owner_user_id`, `workspace_id`, `organization_id`, `team_id`), and reports whether RLS/FORCE RLS and policies are present. It refuses non-PostgreSQL URLs and performs no schema or data mutations. Run it against a restored staging database before designing the complete policy set. It has not yet been run against NOVA's live PostgreSQL schema.


## Runtime-role readiness gate

Added scripts/postgres_rls_role_preflight.py. This read-only check connects using the intended runtime DATABASE_URL and requires an explicit NOVA_RLS_RUNTIME_ROLE. It verifies that the connected role matches that value, is not a superuser, has no BYPASSRLS attribute, does not own protected tables unless FORCE ROW LEVEL SECURITY is active, and that the inspected core tables have RLS enabled and at least one policy.

The gate is intentionally expected to fail today because RLS policies have not been installed. A passing result is necessary but not sufficient: policy expressions still require independent review for owner access, explicit shares, revocation, active workspace/organization membership, child-table joins, and background/service access. The script inspects only the four primary resource tables and does not certify the whole schema.

Example (staging only):

    DATABASE_URL=postgresql+psycopg://...
    NOVA_RLS_RUNTIME_ROLE=nova_app
    python scripts/postgres_rls_role_preflight.py

No database changes are made.
