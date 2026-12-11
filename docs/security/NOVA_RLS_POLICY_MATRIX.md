# NOVA PostgreSQL RLS policy matrix

Status: staged foundation. Migration `0018_rls_context_helpers` installs invoker-safe parsers for transaction-local user/workspace settings; it installs no row policies and does not enable RLS. The application still performs authorization in FastAPI and service code. Do not enable RLS until policy SQL, role grants, transaction-context coverage, and restricted-role PostgreSQL integration tests are reviewed together.

## Authorization rules to preserve

1. **Owner access:** a resource owner may read and mutate their own resource, subject to account status and existing route-level checks.
2. **Explicit recipient access:** a document, resume, or session recipient receives only the permission recorded by an active share row. Revocation must take effect immediately. A recipient grant must not imply access to sibling resources.
3. **Capability-link access:** `session_shares` is a bearer-token capability. It must only expose the exact session after token hash, expiry, and revoked-state validation. Never treat possession of an arbitrary session ID as a share.
4. **Legacy team access:** `team_*` grants remain a separate legacy authorization path. Require active team membership and the exact resource grant; do not infer organization/workspace access from a team ID.
5. **Workspace membership:** workspace membership authorizes workspace administration and workspace-scoped operations where the current API explicitly permits them. It does not automatically make every owner's resource visible to every workspace member.
6. **Child inheritance:** messages, meeting insights, action items, and document chunks inherit access from their parent and must also satisfy owner-consistency constraints. A child row must never be independently visible just because its `user_id` matches.
7. **Private account data:** settings, tokens, plan and usage records are user-private. Authentication/reset/refresh flows may require narrowly scoped service access before a user context exists.
8. **Webhook/system data:** payment event ingestion and other trusted background operations need a dedicated least-privilege service path, not a permissive end-user policy.

## Table-by-table inventory

| Table | Classification | Intended RLS access predicate | Key caveat |
|---|---|---|---|
| `users` | Identity | Self-read/update; narrowly scoped account lifecycle service operations | Password and token-version fields must not be exposed through broad reads |
| `organizations` | Tenant control plane | Active organization members; owner/admin writes | Check organization status and membership status |
| `workspaces` | Tenant control plane | Active workspace and organization members; role-gated writes | Workspace and organization membership must both be active |
| `organization_memberships` | Tenant control plane | Self plus organization owner/admin administration | Avoid recursive policy lookups; use hardened helpers or carefully tested joins |
| `workspace_memberships` | Tenant control plane | Self plus workspace owner/admin administration | Role changes and suspension must be immediately effective |
| `workspace_audit_events` | Audit | Active workspace admins; append by authorized actor | Prefer append-only; restrict update/delete |
| `workspace_invites` | Invitation secret | Workspace admins; token acceptance via narrow service path | Never expose token hashes; enforce expiry and revocation |
| `copilot_sessions` | Primary resource | Owner, active explicit session recipient, valid legacy team grant, or validated capability-link path | Workspace membership alone is not a share |
| `messages` | Child of session | Same principal authorization as parent `copilot_sessions` | Parent session owner and child linkage must be consistent |
| `meeting_insights` | Child of session | Same access as parent session | Migration `0020` enforces `(session_id,user_id)` against the parent session owner |
| `meeting_action_items` | Child of session | Same access as parent session | Migration `0020` enforces `(session_id,user_id)` against the parent session owner |
| `knowledge_collections` | Primary resource | Owner with active organization/workspace membership; no implicit workspace-wide collection visibility | Collection links must match collection owner; collection list/rename/delete and AI collection selection must honor active workspace/org state |
| `documents` | Primary resource | Owner with active workspace/org membership, active `document_shares` recipient, or valid legacy `team_document_access` grant | Collection link must match document owner; share owner must match document owner; workspace/org state and recipient membership are rechecked |
| `document_chunks` | Child of document | Same access as parent document; retrieval joins chunks to the authorized parent and enforces chunk/document owner equality | Composite FK requires `document_chunks(document_id,user_id)` to match `documents(id,user_id)`; never query chunks by document ID alone |
| `resumes` | Primary resource | Owner or active `resume_shares` recipient | Share owner must match resume owner; recipient organization and workspace must both be active; check revocation on every query |
| `user_settings` | User-private | `user_id` equals authenticated principal | No cross-user administrative reads by default |
| `usage_records` | User-private | `user_id` equals authenticated principal; service writes | Aggregates must not leak another user's usage |
| `audio_usage_records` | User-private | `user_id` equals authenticated principal; service writes | Team-credit accounting is separate from this table |
| `account_tokens` | Authentication secret | Narrow token lifecycle service access; no general user listing | Store hashes only; constrain purpose, expiry, and one-time use |
| `email_status` | User-private | Self-read; verified-state updates by verification service | Users must not be able to self-assert verification |
| `refresh_tokens` | Authentication secret | Narrow token lifecycle service access; self-scoped revocation | Never expose token hashes |
| `user_plans` | User-private / billing | Self-read; billing or trusted service writes | Payments are disabled by default; no client-side plan escalation |
| `session_shares` | Capability secret | Session owner manages; token validation uses narrow capability function | Token hash, expiry, and revoked flag are mandatory; no general recipient-user column |
| `document_shares` | Explicit grant | Resource owner manages; recipient reads own grant; policy joins target document | Recipient must be active in same organization/workspace per current share service rules |
| `resume_shares` | Explicit grant | Resource owner manages; recipient reads own grant; policy joins target resume | Recipient must be active in same organization/workspace per current share service rules |
| `session_member_shares` | Explicit grant | Session owner manages; recipient reads own grant; policy joins target session | Grant owner must match session owner; recipient organization and workspace must both be active; check revocation on every query |
| `teams` | Legacy tenant control plane | Team owner and active team members | Keep separate from organizations/workspaces until migration is complete |
| `team_members` | Legacy tenant control plane | Self plus team owner/admin | Suspension must immediately remove downstream access |
| `team_invites` | Legacy invitation secret | Team owner/admin; narrow token acceptance path | Hide token hashes; enforce expiry and one-time acceptance |
| `team_document_access` | Legacy explicit grant | Active team members for exact document; owner/admin grant management | Must join active membership and validate document owner/grantor |
| `team_session_access` | Legacy explicit grant | Active team members for exact session; owner/admin grant management | Role must remain viewer/read-only where configured |
| `team_session_events` | Legacy session child/audit | Authorized team session viewers; append by authorized actor | Inherit exact session grant; restrict mutation/deletion |
| `team_audit_events` | Legacy audit | Team owner/admin; append by authorized actor | Append-only and prevent cross-team reads |
| `credit_ledger` | Financial/accounting | Self rows and narrowly scoped team-credit service access | Idempotency and team membership must be checked; immutable ledger semantics |
| `payment_events` | Webhook/system | Trusted payment webhook/service role only | No end-user table access; payments feature remains disabled by default |

## Context and policy implementation requirements

- `public.nova_current_user_id()` and `public.nova_current_workspace_id()` parse `app.user_id` and `app.workspace_id`; malformed, empty, zero, negative, and out-of-range values resolve to NULL. These are ordinary invoker SQL functions, not `SECURITY DEFINER` helpers, and do not read protected tables. Migration `0018_rls_context_helpers` is PostgreSQL-only and has a downgrade path.
- HTTP bearer authentication and both WebSocket authentication paths now set the user context before loading the authenticated `users` row. `resolve_workspace()` binds the selected workspace only after active organization/workspace membership and viewer-role checks. Workspace administration, direct member addition, invitation creation/list/revocation, and invitation acceptance now bind the validated workspace after their corresponding authorization/token/email checks. Workspace-aware transcription also sets the selected workspace only after `resolve_workspace(..., write=True)` succeeds. The team-session WebSocket binds the authenticated user before team membership and session-grant reads.
- This is not complete entry-point coverage: login, registration, token lifecycle, email verification, webhook, and worker/CLI paths require a separately designed narrowly scoped pre-auth/service-role strategy. `resolve_workspace()` now binds the validated workspace to the current session after organization/workspace membership and viewer-role checks, so routes using that resolver inherit the authorized context. This does not cover routes that read a resource before resolving its workspace, nor background/service entry points; those paths require a separate query-order and role audit before any workspace-dependent policy can be relied on.
- A disposable PostgreSQL CI service upgrades the full Alembic chain, runs `scripts/postgres_rls_context_smoke.py`, and runs `scripts/postgres_rls_policy_probe.py` under a temporary non-login role. The probe validates representative owner-policy `USING`/`WITH CHECK` behavior on a synthetic table only; it does not certify policies on the NOVA application tables or the eventual production runtime role.
- A policy must fail closed when either setting is absent, empty, malformed, or stale. Never trust a caller-supplied workspace ID without the existing membership/role validation.
- A policy helper implemented as `SECURITY DEFINER` must have a fixed safe `search_path`, a non-login owner, narrowly granted EXECUTE privileges, no dynamic SQL, and tests for recursion and privilege escalation. Prefer invoker-safe joins when possible.
- The migration role and runtime role must be distinct. Runtime role must not be superuser, must not have `BYPASSRLS`, and must not own protected tables. Use `FORCE ROW LEVEL SECURITY` where ownership could otherwise bypass policies.
- Include partitioned tables and inherited child tables in inventory. Include views/materialized views and their underlying-table security behavior in the release review.
- Test owner, unrelated user, active recipient, revoked recipient, suspended recipient, expired capability, active team member, suspended team member, workspace viewer, and missing-context cases under the actual restricted runtime role.
- Validate both `USING` and `WITH CHECK` for every policy. A correct read predicate does not prevent cross-tenant inserts or ownership reassignment.

## Rollout gate

RLS remains **not enabled**. Do not create a partial policy migration. First reconcile this matrix with all SQL queries and service entry points, then implement policies in a staging-only migration with rollback, and run the restricted-role integration suite against PostgreSQL. The existing read-only tools `scripts/postgres_rls_inventory.py` and `scripts/postgres_rls_role_preflight.py` are necessary checks, not a certification.


## Pre-authentication and service-entry-point inventory

The following endpoints execute database work before an authenticated end-user context exists. They must not be covered by a broad end-user policy, and they must not receive a caller-selected `app.user_id` or `app.workspace_id`.

| Entry point | Current database access | Required least-privilege design before RLS |
|---|---|---|
| `POST /api/v1/auth/register` | Checks email uniqueness; inserts user, email status and free plan; bootstraps personal organization/workspace and memberships; may issue verification token; may issue refresh token | Narrow registration operation with validated inputs and only the required bootstrap writes; no general table-wide service bypass |
| `POST /api/v1/auth/login` | Looks up user by normalized email; verifies password hash; reads/creates plan; inserts refresh token | Email-scoped credential lookup and narrow plan/refresh-token operations; avoid unrestricted user enumeration or broad user-table access |
| `POST /api/v1/auth/refresh` | Looks up refresh-token hash; reads user and plan; revokes old token; inserts replacement token | Hash-only token lookup, expiry/revocation checks, and narrowly scoped token rotation |
| `POST /api/v1/auth/logout` | Looks up refresh-token hash and revokes it | Hash-scoped revocation only |
| `POST /api/v1/auth/request-password-reset` | Looks up user by email; creates reset token when account exists | Email-scoped lookup and reset-token issuance with generic response preserved |
| `POST /api/v1/auth/reset-password` | Looks up user by email and reset-token hash; updates password; consumes reset token and invalidates other reset tokens/refresh tokens | Token-bound account resolution and atomic password/token update; no arbitrary user update |
| `POST /api/v1/auth/request-verification` | Looks up user by email; creates verification token | Email-scoped lookup and verification-token issuance with generic response preserved |
| `POST /api/v1/auth/verify-email` and `GET /api/v1/auth/verify-email` | Looks up user by email and verification-token hash; consumes token; updates email status | Token-bound account resolution and one-time verification-state transition |
| `POST /api/v1/webhooks/stripe` | Currently rejects while payments are disabled; if enabled, processes trusted provider events | Dedicated webhook identity and narrow payment-event/plan/ledger permissions; never share the end-user role |
| WebSocket authentication | Validates JWT signature/expiry, sets user context, then loads user and related authorization rows | Keep identity context set before protected reads; workspace context only after membership resolution |
| CLI, migration, worker and maintenance scripts | Must be inventoried individually before RLS | Separate roles by purpose; migrations use owner role only during controlled migration, workers receive explicit table/operation grants |

### Important boundary

NOVA currently uses a shared SQLAlchemy engine/session factory for API work. A PostgreSQL RLS policy that depends on an end-user context cannot safely be applied indiscriminately to pre-authentication endpoints: login and account recovery must resolve an account from a supplied email or a one-time token before the application can establish that account's identity. Do not solve this by trusting a raw user ID or workspace ID supplied by the caller.

A future implementation should separate the pre-authentication operations from the ordinary end-user session path, preferably through narrowly scoped database functions or a dedicated non-owner database role with explicit table/column/operation grants and tightly constrained predicates. The registration bootstrap path needs particular care because it creates the initial tenant rows. This inventory is a design gate, not an implemented role or policy change.

### Current release gate

- No pre-authentication RLS policies are installed.
- No dedicated authentication, webhook, worker or migration roles have been provisioned.
- The Stripe webhook remains disabled by the existing feature gate.
- Do not enable RLS until the selected design has integration tests for account enumeration resistance, password reset, token replay/expiry, refresh rotation, registration bootstrap, and privilege boundaries.

## Authentication context binding update

The authenticated tenant context is now bound at these safe points:

- Registration: immediately after the new user row is flushed and an immutable numeric user ID exists, before creating account-owned rows and the personal workspace.
- Login: only after the password hash has been verified, before reading or creating user-owned plan/refresh-token state.
- Refresh: only after the presented opaque refresh token resolves to a non-revoked, non-expired token row, before loading the corresponding user row.
- Logout: only after the presented token resolves to its owning user, before changing its revoked state.

These changes do **not** solve pre-authentication access. Registration's duplicate-email lookup, login's initial user/password lookup, refresh/logout's initial refresh-token lookup, and email-verification/reset token discovery still occur before a trusted principal is established. They must remain on a narrowly scoped authentication database path/role until a dedicated role and grant design is implemented. Do not claim that `users`, `refresh_tokens`, `account_tokens`, or email-status tables are protected by the end-user RLS context merely because later statements in the same request are bound.

Regression coverage is in `tests/test_auth_context_binding.py`; it asserts ordering in the registration, login, refresh and logout handlers. These are source-structure tests, not a substitute for PostgreSQL tests executed with separate authentication and runtime roles.

## Dedicated pre-authentication role preflight

A read-only checker, `scripts/postgres_auth_role_preflight.py`, now evaluates a proposed `NOVA_AUTH_RUNTIME_ROLE` separately from `NOVA_MIGRATION_ROLE`. It rejects superuser/BYPASSRLS, migration-role membership, ownership of public relations, missing database/schema access, missing required authentication-table privileges, missing token-sequence usage, and table-wide UPDATE on `users`. The intended user updates are column-scoped to `password` and `token_version`.

PostgreSQL CI creates a disposable role and narrowly grants the expected privileges before running this checker. This verifies PostgreSQL grant semantics and the preflight's fail-closed checks only. **The FastAPI application still uses the single `DATABASE_URL` / `SessionDB` connection; no separate authentication engine or role is wired into request handling yet.** Do not point production at this role or claim pre-auth isolation until a separate auth-session dependency is implemented and integration-tested for login, registration, refresh/logout, verification, and password reset. Registration provisioning and other account-owned writes still need an explicit service boundary.

The checker is read-only and does not create roles, grant privileges, alter schema, or enable RLS. The CI role fixture exists only in its disposable PostgreSQL service.


## Authentication role column-level boundary

The read-only pre-authentication role preflight now rejects table-wide `SELECT` on `public.users`. It requires column-level `SELECT` only for `id`, `email`, `name`, `password` and `token_version`, and column-level `UPDATE` only for `password` and `token_version`. It also rejects table-level `INSERT`, `DELETE`, `TRUNCATE`, `REFERENCES` and `TRIGGER` on `users`, plus `CREATE` on the public schema. The PostgreSQL CI fixture mirrors these narrow grants.

This is still a grant-eligibility check, not runtime isolation: FastAPI continues to use the shared `DATABASE_URL` / `SessionDB`; no separate authentication engine or session dependency is wired. The preflight does not grant or revoke privileges and must be run against a disposable/staging database before considering any runtime rollout.


## Authentication role: token-table column grants

The disposable PostgreSQL fixture and read-only role preflight now define column-scoped access for all four authentication tables. `users` permits reads of identity/password-validation fields and updates only to password/token-version. `account_tokens` permits the required token lookup/creation fields and updates only to `used`; `refresh_tokens` updates only `revoked`; `email_status` updates only verification fields. Broad table-level SELECT/INSERT/UPDATE and unrelated table privileges are rejected. ORM entity reads include every mapped column, including `created`, so the required read grants explicitly include it.

This remains a grant-contract and CI-fixture improvement only. FastAPI still uses the shared `DATABASE_URL` / `SessionDB`; do not provision production grants or enable a second connection until route-level runtime separation, transaction boundaries, and end-to-end tests are implemented.


## Dedicated authentication connection: first runtime slice

An optional `NOVA_AUTH_DATABASE_URL` now creates a separate SQLAlchemy engine/session factory. When configured, login, refresh, logout, password-reset request/consumption, verification request and verification consumption use that session. The connection must use a distinct credential/role; exact URL equality with `DATABASE_URL` is rejected. A configured connection failure does not fall back to the primary database. When the variable is absent, a compatibility fallback still uses the primary session, so the application is not yet operating in isolated mode by default.

Registration remains on the primary session because it creates the user, plan, personal organization and workspace. Authenticated API operations remain on the primary session; plan bootstrap is deferred until the first authenticated request, since the narrow auth role is not granted access to plan or workspace tables. Run the read-only role preflight against the same schema before setting `NOVA_AUTH_DATABASE_URL`. This is a first runtime slice, not full RLS certification; staging end-to-end tests must verify every route and database grant before production configuration.


## Dedicated authentication role runtime probe

CI now creates a disposable login role with only the documented column-level grants, checks the grant inventory with `scripts/postgres_auth_role_preflight.py`, and then connects as that role through `NOVA_AUTH_DATABASE_URL` using `scripts/postgres_auth_role_integration.py`. The runtime probe now seeds a disposable user through the primary connection, then connects as the restricted role to perform account lookup, refresh-token insertion/row-lock/revocation/rotation, one-time reset-token insertion/lookup/consumption, password/token-version update, and email-verification state insertion/update. It separately verifies that reads from billing plans, organizations and workspaces, email mutation, and refresh-token deletion are denied. The seeded account is removed in a cleanup block. A separate FastAPI TestClient suite now runs with the application configured for two PostgreSQL credentials: primary-role registration-independent fixtures and the restricted authentication role. It covers incorrect passwords, the unverified-account gate, refresh rotation/replay, logout revocation, password-reset ownership/replay/session invalidation, email-verification ownership/replay, and restored access after verification. It also races independent HTTP clients against the same refresh token and password-reset token, requiring one successful consumer and one rejection for each. The disposable user is deleted during cleanup; no SMTP or external service is used. The same suite also checks generic password-reset and verification responses for known versus unknown emails, rejects expired reset/verification tokens, and verifies that suspending a workspace member removes both workspace and organization visibility on subsequent API requests.

This remains a privilege-boundary smoke test, not a full FastAPI authentication-flow integration test. It uses the disposable PostgreSQL service in CI and does not configure Render, create production roles, or grant production privileges. The dedicated connection remains optional in application configuration until staging has been configured and validated. When configured, application startup now requires `NOVA_AUTH_RUNTIME_ROLE`, requires PostgreSQL, checks the connected auth role matches the expected role, confirms it differs from the primary role, and rejects superuser/BYPASSRLS credentials. The startup check does not provision grants or certify all object privileges; the CI/staging preflight remains required.


### Active organization and resource-owner checks

- Workspace resolution now requires an active organization as well as active workspace, organization membership, and workspace membership. The implicit personal-workspace path now validates both membership layers and both status flags before binding tenant context.
- Member-share creation for documents, resumes, and sessions now rejects recipients whose organization is suspended, even if their individual membership rows remain active.
- Shared document, resume, and session list/read queries now require the organization's active state and require the grant's recorded owner ID to match the resource owner's user ID. The shared-document retrieval path used by AI document context applies the same owner and organization checks.
- These are application query guards and PostgreSQL HTTP integration checks; they do not substitute for RLS. Application-table RLS remains disabled pending full policy and runtime-role certification.


## Knowledge child-integrity implementation

- Migration `0019_knowledge_child_integrity` is PostgreSQL-only and fail-closed. Before adding constraints it rejects any document chunk whose `user_id` differs from its parent document and any document collection link whose collection owner differs from the document owner. It adds a composite document-chunk owner foreign key and a deferred composite document-to-collection owner foreign key. It does not repair or rewrite existing rows.
- Collection listing now returns only the authenticated owner's collections in active workspaces/organizations. Collection rename/delete validates the active workspace before mutation. AI collection selection validates the collection workspace and scopes its document IDs to the same owner and workspace. Document listing, collection moves, deletion, and reindex operations enforce active workspace membership for workspace-bound resources.
- Both AI answer paths retrieve chunks by joining the authorized document and requiring `document_chunks.user_id = documents.user_id`; a chunk cannot be pulled into a response solely because its `document_id` was included in an authorized ID list.
- `scripts/tenant_integrity_preflight.py` now reports document-chunk owner mismatches and document/collection owner mismatches. PostgreSQL HTTP integration tests verify that same-workspace membership does not reveal another user's private collection, API and database checks reject cross-owner collection links, mismatched chunk inserts fail, and organization suspension hides workspace documents and collections.
- These checks complement RLS staging; they do not enable application-table RLS.


- Migration `0020_session_child_integrity` adds composite foreign keys for meeting insights and action items. It checks for owner mismatches first and refuses to install over inconsistent rows. Message rows do not contain a separate `user_id`; they inherit authorization through their parent session relationship.
