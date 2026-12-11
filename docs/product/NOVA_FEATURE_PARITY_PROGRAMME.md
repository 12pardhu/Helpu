# NOVA — HuddleMate Feature-Parity Programme

Last reviewed: 2026-12-11
Repository: `12pardhu/Helpu`
Working branch: `feat/commercial-copilot-blueprint`

## Objective

Deliver NOVA as an independently implemented product with equivalent user outcomes to all publicly advertised HuddleMate.ai capabilities that can be responsibly reproduced. This is not a claim of access to HuddleMate private source code, internal services, or undocumented features. NOVA retains its own name, architecture, implementation, and integrations.

## Five phases

### Phase 1 — Product and repository audit
- [x] Inventory public HuddleMate capability areas.
- [x] Audit the existing NOVA/HELPU web, desktop, API, data, collaboration, usage and security foundations.
- [x] Identify implementation gaps separately from provider/device/release gates.
- [ ] Maintain a capability-by-capability evidence matrix as each item is verified.

### Phase 2 — Missing capability implementation
- [x] Reuse existing live audio, transcription, question detection, AI answer, screen analysis, coding response, knowledge retrieval, session history, collaboration, quotas and credits foundations.
- [x] Add a persisted, user-scoped in-app notification inbox with unread filtering, per-item read state, read-all and preference-aware optional event suppression. (Event producers still need wiring across every product workflow.)
- [x] Wire in-app notifications for workspace/team invitations, direct resume/session sharing, workspace role changes/suspensions, and team document/session share and revoke events.
- [ ] Complete invitation and account notification email delivery.
- [ ] Add end-to-end capture lifecycle, audio quota exhaustion, team-credit debit and collaboration reconnect/resync tests.
- [ ] Close remaining adaptive interview and session review workflow gaps identified by manual product walkthrough.

### Phase 3 — Web and desktop parity
- [x] Web and Electron client foundations exist.
- [x] Floating desktop companion, opacity, always-on-top and explicit capture controls exist.
- [x] Continuous screen understanding has visible opt-in controls and bounded sampling.
- [x] Windows installer and unsigned macOS package workflows exist.
- [ ] Complete responsive/accessibility/localization audit.
- [ ] Validate device selection, permissions, system audio, screen capture, shortcuts and overlay on physical Windows/macOS systems.

### Phase 4 — Integrations and commercial readiness
- [x] AI, transcription and vision provider adapters exist.
- [x] Server-enforced AI/audio usage allowances and personal/team credit ledger exist.
- [x] Stripe Checkout and signed, idempotent webhook foundations exist behind disabled-by-default payment gating.
- [x] Organization/workspace membership, resource sharing and audit foundations exist.
- [ ] Validate provider-backed requests with real credentials.
- [x] Workspace invitations already call the Resend adapter when configured; added notification inbox API and retained safe fallback when email is not configured.
- [ ] Wire all product workflow events and account notification email delivery to a configured email provider.
- [ ] Validate Stripe test mode with owner-supplied merchant configuration before considering any payment activation.
- [ ] Add shared pub/sub for multi-instance collaboration push if required by deployment topology.

### Phase 5 — Verification and release
- [x] Restore green CI on commit `164d254` (GitHub Actions run `48793855012` succeeded); re-run after each subsequent implementation batch.
- [x] Refine the subscription/usage dashboard with live quota progress, personal/team credit balances, billing state, and responsive plan cards; payments remain disabled by default.
- [ ] Verify the complete Alembic upgrade chain against a disposable PostgreSQL database.
- [ ] Run full authenticated browser user journeys and multi-user collaboration tests.
- [ ] Run provider-backed AI, transcription and vision smoke tests.
- [ ] Perform Windows/macOS device and package acceptance.
- [ ] Complete final tenant-isolation, privacy, rate-limit and operational review.
- [ ] Confirm persistent production database, backups, monitoring and rollback plan.
- [ ] Obtain explicit owner approval before production deployment, enabling payments, changing production secrets/grants, or enabling application-table RLS.

## Current known release gates

- Latest branch commit before this programme update: `d2dcd957942ccccd3deb856403fed8993a9a9ee3`.
- The latest CI run reported 156 passed and one failed backend test. The failing quota test registered an account after many other suite tests had consumed the shared per-IP authentication rate-limit bucket. The test is being isolated by increasing its auth limit and explicitly disabling email-verification gating for that test.
- In-app notifications are persisted and now cover invitations, direct resource shares, workspace access changes, and team resource share/revoke events. Email notification coverage remains partial and depends on configured provider credentials.
- Real provider credentials, Stripe merchant configuration, Apple signing/notarization and physical device acceptance are not available from repository code alone.
- WebSocket fan-out is process-local; persisted events and REST resynchronization/polling provide recovery, but shared pub/sub is a scaling improvement.
- No production deployment, payment activation, production database mutation, production secret change, or application-table RLS enablement is authorized by this programme.

## Completion rule

A phase is complete only when its checklist has evidence in code, automated tests, or documented acceptance results. A planned capability or a passing build alone is not evidence that a live external integration or physical-device workflow works.
