# HELPU Phase 10 — HuddleMate Parity Completion

## Objective

Complete the remaining capabilities identified in the December 10, 2026 HuddleMate comparison screenshots while preserving all Phase 1–9 behavior. Delivery is one Phase 10 program with independently testable workstreams; it is not complete until the required automated checks and platform acceptance gates pass.

## Baseline corrections discovered during repository review

The existing parity document is stale/inconsistent with later phase implementation notes. The following are already present in the repository and must be extended or verified rather than rebuilt:
- Browser/Electron microphone and system-audio capture scaffolding, authenticated WebSocket transcription, and question classification.
- User-selected screenshot analysis endpoint and desktop/browser capture path.
- Embedding generation and cosine-ranking modules, with lexical fallback; provider configuration and production semantic-retrieval validation remain to be verified.
- Source references for resume/document context in Copilot answers.
- Electron always-on-top, opacity range (55–100%), and capture controls described in Phase 6.
- Team membership/invites and read-only expiring session shares from Phase 9.

These items are not automatically considered production-complete: each must have end-to-end tests and documented provider/platform acceptance evidence.

## Phase 10 workstreams

### 10A — Live audio and meeting copilot
- Harden microphone and system-audio capture lifecycle, explicit permission UX, device selection, reconnect/backoff, cancellation, and clear capture state.
- Complete low-latency streaming transcription and speaker/segment handling where supported by the selected provider.
- Connect transcript segments to question detection, rolling session context, and grounded Copilot answers.
- Add provider health/diagnostics, latency metrics, bounded buffering, and tests for provider failure, reconnect, empty audio, and session ownership.
- Never record or transmit without explicit user action; do not add stealth capture.

### 10B — Screen intelligence and coding workflow
- Harden user-selected screen/window capture and vision-provider calls.
- Add opt-in continuous screen understanding as a visible, user-controlled capture session with pause/stop, sampling limits, privacy indicator, and no hidden/background capture.
- Route visual context into the current Copilot session and detected-question workflow.
- Add coding-interview answer structure: problem restatement, approach, complexity, implementation, edge cases, and tests; do not claim code execution unless an execution sandbox exists.
- Test image size/type validation, provider errors, account isolation, and capture stop behavior.

### 10C — Retrieval and answer evidence
- Verify configured embedding providers and make semantic retrieval operational with safe lexical fallback.
- Add retrieval diagnostics and measurable relevance/recall tests; prevent cross-account and cross-collection retrieval.
- Preserve source references in generated answers and make citations traceable to document/chunk identifiers and snippets.
- Do not make an embedding provider mandatory for local/dev operation.

### 10D — Desktop release and parity
- Verify Windows capture, permissions, floating overlay, opacity, and keyboard controls in an actual Windows runtime.
- Add macOS packaging/build workflow and document macOS signing/notarization requirements; do not claim signed distribution without credentials.
- Add platform capability checks and graceful unsupported-device errors.
- Keep Electron context isolation, sandboxing, narrow preload API, and explicit user capture controls.

### 10E — Teams and collaboration
- Add team-owned document/knowledge collections and explicit membership/role permissions.
- Add team session sharing with owner/member/viewer permissions, revocation, audit trail, and access checks on every API/WebSocket read and write.
- Add real-time collaborative session updates using authenticated WebSockets, with presence, reconnect/resync, and conflict-safe message ordering.
- Preserve existing personal data isolation and existing read-only public share links.

### 10F — Usage, trial, credits, and payments
- Implement server-enforced plan quotas and trial-minute accounting using authoritative server-side usage records.
- Add an append-only credit ledger, organization credit pools, grants, debits, refunds, and idempotency keys.
- Add pay-per-use billing and payment checkout/webhook adapter. Payment secrets must be environment configuration only; webhook signatures and replay protection are mandatory.
- Billing must fail closed: no provider configured means checkout is disabled and no charge is represented as successful.
- Add invoices/transaction history and admin controls only with audit logging.
- Test concurrent usage, quota boundaries, webhook replay, duplicate events, refunds, and cross-account/team access.

## Required quality gates

- Unit and API tests for every new service, endpoint, permission, and failure mode.
- Alembic migration upgrade from the current production revision (0007) and downgrade safety review.
- Existing 53-test baseline remains green.
- Backend compile, pytest, Alembic upgrade, Docker build, web build, desktop build, and Windows installer CI pass.
- Add macOS package CI where runner/tooling permits; signing/notarization remains a release configuration task.
- Live smoke tests with real configured AI, transcription, and vision provider credentials.
- Manual Windows and macOS device/runtime acceptance where available.
- Full authenticated user journey and multi-user team collaboration tests.
- No production deployment until CI passes and release notes/configuration requirements are reviewed.

## Delivery and status rules

- Work on `feature/phase10-huddlemate-parity`; do not modify production `main` directly.
- Implement in small commits/sub-workstreams (10A–10F), with tests and migration per workstream.
- A capability is **Implemented** only when its user-facing path and backend behavior exist.
- A capability is **Verified** only when automated tests pass and required live/platform acceptance evidence exists.
- External provider credentials, payment merchant onboarding, Apple signing/notarization, and physical-device checks must be called out as configuration or manual release gates, never fabricated.
- Merge and deploy only after the Phase 10 release candidate passes all quality gates.

## Current implementation progress

### Implemented on the Phase 10 branch
- Added a visible, opt-in continuous screen-sharing mode to web and desktop Copilot. It samples a reduced frame every eight seconds and stops on user action or capture-track termination.
- Added a structured coding-interview response contract and unit tests.
- Added macOS DMG/ZIP packaging targets and a macOS CI package job. Packages are unsigned unless release credentials are configured.
- Added configurable monthly AI request allowances and live-audio minute allowances. The live transcription WebSocket checks remaining allowance, records usage, and can debit purchased credit seconds beyond the plan allowance.
- Added Stripe Checkout creation, webhook signature/timestamp validation, duplicate-event protection, a credit ledger, personal/team balances, and a billing/usage UI.
- Added team document sharing, team-shared session access, viewer/editor enforcement, team session event persistence, authenticated collaboration WebSockets, and a Teams UI.
- Connected shared team documents and shared team session context to Copilot and meeting analysis.
- Added automated tests for allowance calculations, Stripe webhook idempotency, team document access, session roles, and collaboration event persistence.
- Updated the parity inventory to distinguish already-existing Phase 1–9 code from new Phase 10 work.

### Remaining implementation / release work
- Run and fix the latest full CI workflow on the final branch head; earlier intermediate runs exposed and then received fixes for a WebSocket indentation error, a frontend regex syntax error, and missing meeting team_id schema support.
- Verify the full Alembic upgrade chain from production revision 0007 through Phase 10 revisions 0008–0010.
- Add/finish end-to-end tests for the continuous screen sampling lifecycle, live audio quota exhaustion, team credit debit, and shared session WebSocket reconnect/resync.
- Validate Stripe test-mode checkout with configured credentials; production payments remain disabled until the owner supplies merchant credentials and a configured Stripe price.
- Validate actual AI, speech and vision provider requests with real credentials.
- Perform authenticated web user-journey testing and Windows/macOS runtime device acceptance.
- For multi-instance collaboration, replace process-local WebSocket fan-out with shared pub/sub or add a polling fallback in the client. Durable event history already exists.
- Confirm production database backups/persistence and release configuration before deploying.

No production deployment has been triggered from this feature branch.