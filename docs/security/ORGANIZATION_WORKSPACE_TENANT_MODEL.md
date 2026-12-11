# NOVA Organization and Workspace Tenant Model

**Decision status:** Proposed implementation target; no schema migration in this document.

## Goals

- Support one user belonging to multiple customer organizations.
- Keep personal workspace data separate from organization workspace data.
- Make the active organization an authorization context, never a trusted client assertion.
- Preserve existing personal records and existing team shares during migration.
- Make tenant boundaries testable at the database and API layers.

## Domain model

### Organization
- `id` primary key
- `name`, `slug`
- `status` (`active`, `suspended`, `deleted`)
- `created_by_user_id`, timestamps

### Workspace
- `id`, `organization_id`
- `name`, `kind` (`personal`, `team`, `department`)
- `created_by_user_id`, timestamps
- Unique organization-scoped workspace slug/name policy

### OrganizationMembership
- `organization_id`, `user_id`
- `role` (`owner`, `admin`, `member`, `viewer`)
- `status` (`invited`, `active`, `suspended`)
- Unique (`organization_id`, `user_id`)

### WorkspaceMembership
- `workspace_id`, `user_id`
- `role` (`owner`, `admin`, `editor`, `viewer`)
- `status`
- Unique (`workspace_id`, `user_id`)

### Workspace-scoped resources
All organization-owned records carry a non-null `workspace_id` and, where query performance and policy clarity require it, a denormalized `organization_id` constrained to match the workspace's organization:
- Copilot sessions; messages inherit scope through session.
- Meeting insights and action items.
- Knowledge collections, documents and document chunks.
- Resumes and extracted content.
- Team/session shares, collaboration events and audit events.
- Usage records, quotas and credit-ledger entries.
- Stored files, exports, generated artifacts and background jobs.

User profile, credentials and personal preferences remain user-scoped. Personal data is not silently moved into an organization.

## Request authorization flow

1. Validate access token and token version.
2. Resolve requested workspace from route/resource context; never use a raw `organization_id` from request body as proof of access.
3. Confirm active OrganizationMembership and WorkspaceMembership.
4. Load the resource with both its resource ID and authorized workspace ID in the query.
5. Apply operation-specific role policy.
6. Emit an audit event for sensitive changes.
7. Include workspace/organization identifiers in queued jobs and re-check membership when the job executes.

A missing or unauthorized resource should return a consistent non-enumerating 404 where appropriate. Role denials return 403 only after membership/resource scope is established.

## PostgreSQL row-level security

RLS is a second line of defense, not a replacement for application checks. Enable only after:
- All tenant tables have workspace/organization scope.
- Every pooled connection sets transaction-local context with `SET LOCAL`.
- Context is cleared automatically at transaction end and cannot leak between pooled requests.
- Migrations, workers, admin tasks and health checks have explicit least-privilege policies.
- Tests prove missing context denies access and context cannot be forged by end users.

## Safe migration sequence

1. Inventory row counts, ownership relationships, orphan references and existing team shares.
2. Create organizations/workspaces/membership tables without changing existing reads.
3. Create one personal organization/workspace per existing user, preserving the user ID as owner.
4. Backfill workspace IDs in dependency order: sessions/documents/collections/resumes first; then messages, chunks, insights, action items, usage and share/event tables.
5. Validate counts, nulls, ownership joins, duplicate memberships, and all foreign keys.
6. Deploy dual-read/dual-write compatibility only if required; keep old owner checks active during the transition.
7. Switch API reads/writes to workspace-scoped query helpers behind a feature flag.
8. Run cross-tenant tests and a restore rehearsal against a production-like copy.
9. Enforce NOT NULL, composite foreign keys/uniqueness and then RLS.
10. Remove compatibility paths only after telemetry confirms no legacy path is used.

## Required constraints and indexes

- Unique membership per organization/user and workspace/user.
- Unique organization slug.
- Composite indexes beginning with `workspace_id` for high-volume resource queries.
- Composite ownership constraints for share tables, ensuring the shared resource belongs to the same workspace/organization as the share.
- Foreign keys with deliberate deletion policy; avoid cascading deletion of customer data on a membership removal.
- Audit events append-only at the application role level.

## Test gates

- User A cannot list, read, update, export, delete, reindex, retrieve, summarize or screen-context access User B's resources.
- Organization A cannot access Organization B's resources even when numeric IDs are guessed.
- A user in two organizations sees only the active workspace's records.
- Workspace viewer/editor/admin roles are enforced consistently in REST and WebSocket flows.
- Revoked/removed membership immediately denies new HTTP, WebSocket and queued-job access.
- Signed share links are limited to their exact resource, expiration and revocation state.
- Search, embeddings, caches, logs, telemetry, exports and object storage cannot leak cross-workspace data.
- Backup restore preserves memberships, ownership, audit history and referential integrity.

## Explicit non-goals for this step

No schema is migrated, no live customer data is rewritten, no Neon project/database is created, no production secret is changed and no production deployment is performed by authoring this design.
