# Commercial AI Copilot — Product & Engineering Blueprint

**Status:** Approved direction; implementation blueprint v1  
**Product name:** NOVA  
**Repository:** `12pardhu/Helpu`  
**Implementation branch:** `feat/commercial-copilot-blueprint`  
**Reference product:** HuddleMate (publicly observable feature parity target)  
**Product category:** Real-time AI interview, meeting, sales and technical-work copilot  
**Platforms:** Web + desktop  
**Commercial model:** Free allowance + usage-based minutes; team/enterprise capability  
**Payments:** Excluded from the NOVA launch; checkout and payment webhooks remain disabled by default.

---

## 1. Executive product definition

Build a commercially viable, cross-platform AI copilot that receives user-authorized audio and visual context, maintains a live conversation state, retrieves relevant user-provided knowledge, and generates concise, grounded, configurable suggestions. The product consists of a web workspace, a desktop companion, a real-time AI orchestration backend, and multi-tenant SaaS administration.

The target is functional parity with the public HuddleMate feature catalogue—not copying its source code, private implementation, proprietary assets, wording, or brand. All implementation, visual design, copy, and architecture must be independently authored. Public marketing claims are treated as claims, not verified technical guarantees.

### Product principles
1. **Useful before clever:** fast, concise, context-aware suggestions with source grounding.
2. **User-controlled capture:** clear microphone, system-audio and screen/window permissions; visible capture state and stop controls.
3. **Privacy by default:** tenant isolation, least privilege, encryption, retention controls, auditability and no model training on customer data by default.
4. **Honest capabilities:** no claims of invisibility, undetectability, guaranteed sub-second latency, or universal OS support. OS capture-exclusion APIs may be used only where officially supported and clearly described.
5. **Graceful degradation:** transcription, vision, retrieval and generation are independently switchable; failure in one provider does not crash a session.
6. **Commercial readiness:** metering, quotas, support diagnostics, observability, backups, migrations and incident runbooks.
7. **Modular independence:** web, desktop, API and AI provider adapters communicate through versioned APIs/events; existing separate products remain independent.

## 2. Target users and jobs to be done

- **Interview candidate / professional:** organize truthful experience into concise, relevant responses; explain concepts; recall resume/project facts.
- **Meeting participant:** understand context, capture decisions, surface relevant notes, and produce summaries/actions.
- **Sales / customer-facing professional:** retrieve approved product facts, pricing, scripts and objection-handling material.
- **Technical practitioner:** understand on-screen coding/problem context and receive explanations, test ideas and complexity analysis.
- **Team administrator:** manage members, shared knowledge, policy, usage and access.
- **Platform operator:** manage tenants, provider health, abuse, support and service reliability without unrestricted access to customer content.

## 3. Scope and feature requirements

### 3.1 Web workspace
- Public marketing pages, product tour, pricing/usage explanation, download page, status and legal pages.
- Registration, login, logout, email verification, password reset, session revocation and optional MFA.
- Onboarding wizard: use case, language, response style, consent/privacy notice, upload knowledge.
- Dashboard: start session, recent sessions, usage, provider status, quick actions.
- Copilot workspace: live transcript, detected prompts/questions, generated suggestions, pinned items, response style and context controls.
- Session types: interview, meeting, sales, technical/coding, trivia/general and custom assistant.
- Knowledge library: upload, preview, tag, organize, replace, delete, re-index and source inspection.
- Resume profile: extract, review/edit, version, map evidence to roles/projects/skills; never invent credentials.
- Session history: transcript, summary, actions, pinned responses, permitted recording playback/export/delete.
- Analytics: session duration, usage, user-controlled practice metrics and reliability; do not score hiring suitability or infer protected traits.
- Settings: profile, language, appearance, shortcuts, capture preferences, data retention, export/delete account, AI provider status.
- Admin/team workspace: tenant, roles, invitations, shared knowledge, usage allocation, audit log, policy and support diagnostics.
- Billing UI is deferred; display plan/usage state from an entitlement interface without collecting payment in this release.

### 3.2 Desktop companion
- Windows first, macOS next; Linux assessed after parity. Keep Electron + React + TypeScript already present.
- Auth via short-lived access token and refresh/re-auth flow; OS secure storage for refresh token.
- Floating companion window; always-on-top toggle; reposition, resize, minimize, collapse and pin response.
- Keyboard shortcuts configurable and conflict-aware.
- Themes, font size, density and adjustable opacity.
- Explicit device selection for microphone and system audio; permission prompts and capture indicators.
- Explicit display/window/region selection for visual context; manual screenshot capture and optional user-enabled periodic capture with a visible indicator.
- User-controlled stop/pause, capture source status, provider/network status and local diagnostics.
- Screen-share capture exclusion only through documented OS APIs where supported, opt-in, and never represented as undetectable or guaranteed. No task-manager hiding, anti-cheat bypass, process concealment or third-party security evasion.
- Secure IPC: context isolation, sandbox, no renderer Node access, strict preload allowlist, origin validation and typed messages.
- Desktop auto-update signing, release channels, crash reporting with content redaction and installer notarization/signing.

### 3.3 Live audio and transcription
- Stream audio chunks over authenticated WebSocket with session ID, sequence number, codec/sample-rate metadata and timestamps.
- Support microphone and (where user-authorized and OS-supported) system audio as separate tracks.
- Provider adapters: OpenAI-compatible transcription and Deepgram initially; adapter interface for future providers.
- Partial and final transcript events, speaker/source labels when available, confidence and timestamps.
- Backpressure, chunk retry policy, reconnect/resume, duplicate suppression and bounded buffering.
- Maintain conversation context with rolling summaries and configurable context window.
- Audio recording is optional, separately consented, encrypted and retention-controlled; transcription-only mode is default.
- Handle echo, silence, device changes, permission revocation and network interruptions.

### 3.4 AI response engine
- Detect user question/request boundaries from transcript events and manual trigger.
- Classify intent: behavioral, technical, coding, factual recall, sales objection, meeting decision, action item, clarification or general.
- Build context from recent conversation, rolling summary, selected session type, response style and authorized knowledge sources.
- Response styles: concise, detailed, STAR, technical explanation, step-by-step, executive summary, objection handling and custom.
- Output structured response with answer, evidence/source references, confidence/caveat, suggested follow-up and generation metadata.
- Streaming responses, cancel/regenerate, pin, copy, rate feedback and edit instructions.
- Prevent fabricated resume facts: cite source passages, mark missing evidence, ask user to confirm uncertain details.
- Provider abstraction for OpenAI-compatible, Anthropic and Gemini; configurable model allowlist, timeout, retry, rate limit and cost ceiling.
- Prompt injection defense: retrieved documents and screen text are untrusted data, never system instructions; sanitize and isolate context.
- Safety/policy layer for sensitive data, secrets, harmful requests and high-impact employment decisions.

### 3.5 Screen understanding and coding support
- Capture only user-selected screen/window/region, never silently capture all displays.
- OCR and visual model adapter; redact configurable sensitive regions before upload.
- Detect visible question/problem, extract text, identify code language and summarize relevant UI state.
- Generate explanation, algorithm outline, edge cases, complexity, tests and optional code suggestions.
- Show detected source image/time and allow correction when OCR is wrong.
- Avoid claims of universal support for LeetCode/HackerRank or guaranteed accuracy.
- Store screenshot only if user explicitly enables session retention; otherwise transient processing.

### 3.6 Knowledge and retrieval
- Upload PDF, DOCX, TXT, Markdown initially; enforce MIME sniffing, size limits, malware scan hook and safe parsing.
- Document lifecycle: uploaded -> scanning -> extracting -> chunking -> embedding -> indexed / failed.
- Tenant-scoped documents, collections, tags, source metadata, versions and deletion.
- Chunk metadata includes tenant, owner, document, page/section, offsets, hash, embedding model/version and ACL.
- Hybrid retrieval: lexical ranking + vector similarity + optional reranking; deduplicate and cite source snippets.
- Start with Postgres + pgvector when available; retain lexical fallback. Migration from existing SQLite/local semantic retrieval must be tested.
- Re-index on embedding model changes; idempotent jobs and retry queue.
- Per-session knowledge selection and explicit “use all allowed knowledge” preference.

### 3.7 Session, collaboration and analytics
- Session lifecycle: draft -> active -> paused -> completed -> archived/deleted.
- Events: session created, capture started/stopped, transcript partial/final, question detected, response streamed/completed, item pinned, collaborator joined/left, export created.
- Session sharing via expiring invitation links and role-based permissions; host can revoke access.
- Collaboration roles: owner, editor, viewer. Explicit handoff/control permission; no anonymous write access.
- Session timeline with transcript, responses, sources, pins, notes and optional recording.
- Export Markdown/PDF/JSON; redact sensitive data option.
- Analytics are descriptive and user-facing; no covert employee monitoring.

### 3.8 SaaS, tenancy and governance
- Tenant model supports individual workspaces and organizations.
- Roles: platform_owner, platform_support (restricted), tenant_owner, tenant_admin, member, guest.
- Every tenant-owned row includes tenant_id; enforce authorization in service layer and PostgreSQL RLS where practical.
- Invitation acceptance, seat limits, member suspension, ownership transfer and audit log.
- Entitlement interface: plan, included free allowance, minute balance, concurrency and feature flags. Billing/payment provider is not implemented now.
- Meter active assist time only while a user explicitly starts capture/assistance; pause/stop must stop metering. Idempotent usage events.
- Usage ledger is append-only; adjustments require reason and actor. Minutes never expire only if later selected as a commercial policy.
- Platform admin can see service/usage metadata; content access is denied by default and audited/break-glass only.
- Data export and account deletion workflows; retention configuration per tenant and legal hold support.
- DPA-ready data map, subprocessors register, incident process and security contact.

## 4. Non-functional requirements and release gates

- **Latency targets (measured, not marketing promises):** audio partial transcript p95 < 1.5s; question detection p95 < 1.0s after final transcript; first streamed token p95 < 2.0s excluding provider/network outliers. Establish baselines before enforcing.
- **Availability:** initial beta objective 99.5% monthly API availability; raise after operational maturity.
- **Security:** TLS; encrypted managed database/storage; secrets in environment/secret manager; password hashing with Argon2id preferred (PBKDF2 legacy migration supported); short-lived access tokens; rotating refresh tokens; CSRF protection for cookie auth; rate limiting; input validation; audit trails.
- **Isolation:** automated cross-tenant access tests for every tenant-scoped endpoint and background job.
- **Reliability:** health/readiness endpoints, structured logs, tracing, metrics, queue retries, dead-letter handling and backup/restore drills.
- **Accessibility:** keyboard navigation, focus states, screen-reader labels, contrast and reduced-motion support.
- **Compatibility:** current supported Windows/macOS versions documented; browser matrix for current Chrome/Edge/Safari/Firefox where APIs permit.
- **Privacy:** data minimization, clear consent, no recording by default, configurable retention, deletion verification and no training by default.
- **Quality gates:** lint, typecheck, unit, integration, migration, API contract, tenant-isolation, desktop IPC security, E2E smoke and dependency/security scans must pass before release.

## 5. Proposed architecture

### 5.1 Monorepo layout (incremental migration; do not delete working code)
```
apps/
  web/                 # existing React/Vite workspace; evolve to product web
  desktop/             # existing Electron companion
  api/                 # FastAPI application (existing root API migrated gradually)
packages/
  contracts/           # OpenAPI-derived TS types, event schemas
  ui/                  # shared design primitives where practical
  config/              # shared lint/tsconfig/env schemas
services/
  ai-orchestrator/     # provider routing, prompt/context assembly
  ingestion-worker/    # document parsing, chunking, embeddings
  realtime-gateway/    # websocket session/audio gateway (can begin in API)
infra/
  render/              # render.yaml and operational configuration
  db/                  # migrations, seeds, RLS policies
docs/
  product/             # PRD, architecture, threat model, runbooks
```

Do not split deployables prematurely. Start as a modular FastAPI service plus worker process; extract realtime gateway only when measured load requires it.

### 5.2 Runtime flow
1. Web/desktop authenticates and obtains a scoped session token.
2. Client requests session start; API checks tenant membership, entitlements and capture consent.
3. Client streams authorized audio chunks to realtime endpoint.
4. Transcription adapter emits partial/final transcript events.
5. Orchestrator updates conversation state and detects a question.
6. Retrieval service fetches authorized knowledge chunks; screen context is added only if user enabled/captured it.
7. LLM adapter streams structured response events.
8. API persists transcript/response metadata according to retention settings and emits usage ledger events.
9. Web/desktop renders response and source evidence.
10. Session stop closes streams, finalizes summary, stops usage metering and applies retention policy.

### 5.3 Deployment
- Render web/API service and background worker; separate services only when required.
- Neon PostgreSQL as durable source of truth; enable pgvector if supported by selected Neon plan.
- Object storage for encrypted audio/document artifacts; no ephemeral filesystem for durable user data.
- Redis/Valkey-compatible queue only if async ingestion/realtime fanout requires it; keep free-tier constraints explicit.
- Render secrets for JWT, provider keys, database URL, storage credentials and email provider.
- GitHub Actions: web build, desktop build, Python lint/typecheck/tests, migration check, dependency scan and packaging.
- Staging environment with synthetic data; production environment isolated.
- Automated DB backups and documented restore procedure. Never claim production-ready until restore has been tested.

## 6. Data model (initial logical schema)

All IDs UUID; timestamps UTC; use tenant_id on tenant-owned entities. Store large blobs in object storage, not PostgreSQL.

| Table | Key fields / purpose |
|---|---|
| users | id, email_normalized, password_hash, email_verified_at, status, created_at |
| tenants | id, name, slug, type(individual/org), status, created_at |
| tenant_memberships | tenant_id, user_id, role, status, invited_by, joined_at |
| refresh_tokens | id, user_id, token_hash, device_id, expires_at, revoked_at |
| devices | id, user_id, platform, app_version, last_seen_at, revoked_at |
| user_preferences | user_id, tenant_id, locale, theme, response_style, shortcuts_json |
| assistants | id, tenant_id, owner_id, name, type, instructions, config_json, visibility |
| sessions | id, tenant_id, owner_id, assistant_id, title, session_type, status, started_at, ended_at, retention_policy |
| session_participants | session_id, user_id, role, joined_at, left_at |
| transcript_segments | id, tenant_id, session_id, source, speaker_label, text, start_ms, end_ms, is_final, confidence |
| session_summaries | id, tenant_id, session_id, summary, decisions_json, action_items_json, generated_at |
| ai_responses | id, tenant_id, session_id, trigger_segment_id, response_type, content_json, provider, model, latency_ms, status |
| pinned_items | id, tenant_id, session_id, response_id, user_id, note, created_at |
| knowledge_collections | id, tenant_id, owner_id, name, description, visibility |
| documents | id, tenant_id, collection_id, owner_id, filename, mime_type, object_key, checksum, status, version, retention_until |
| document_chunks | id, tenant_id, document_id, chunk_index, content, page_number, metadata_json, embedding, embedding_model |
| screen_artifacts | id, tenant_id, session_id, object_key, captured_at, source_type, retention_until, redaction_state |
| audio_artifacts | id, tenant_id, session_id, object_key, duration_ms, consented_at, retention_until |
| usage_ledger | id, tenant_id, user_id, session_id, event_type, quantity_seconds, idempotency_key, metadata_json, created_at |
| entitlements | id, tenant_id, plan_code, included_seconds, concurrency_limit, feature_flags_json, valid_from, valid_until |
| invitations | id, tenant_id, email, role, token_hash, expires_at, accepted_at |
| audit_events | id, tenant_id, actor_user_id, action, resource_type, resource_id, metadata_json, created_at |
| provider_configs | id, tenant_id nullable, provider, encrypted_secret_ref, model_allowlist, status |
| feedback | id, tenant_id, user_id, session_id, response_id, rating, comment, created_at |
| jobs | id, tenant_id, type, payload_json, status, attempts, available_at, completed_at |

### Database invariants
- Unique normalized email; unique tenant slug.
- Unique (tenant_id, idempotency_key) for usage events.
- Foreign keys include tenant boundaries where possible.
- No query by untrusted tenant_id without membership authorization.
- Vector index is tenant-filtered; never retrieve across tenants.
- Soft deletion only where retention/legal requirements justify it; physical purge job must exist.
- Store token hashes, not raw refresh/invitation tokens.
- Usage ledger immutable; adjustments are separate compensating entries.

## 7. API and realtime contract (v1)

Base path: `/api/v1`; JSON REST except realtime streaming. All authenticated endpoints require user identity and active tenant context.

### Authentication and workspace
- POST `/auth/register`
- POST `/auth/login`
- POST `/auth/refresh`
- POST `/auth/logout`
- POST `/auth/verify-email`
- POST `/auth/password/forgot`
- POST `/auth/password/reset`
- GET `/me`
- GET/POST `/tenants`
- GET/POST `/tenants/{tenant_id}/members`
- PATCH/DELETE `/tenants/{tenant_id}/members/{member_id}`
- POST `/tenants/{tenant_id}/invitations`
- POST `/invitations/accept`

### Assistants and sessions
- GET/POST `/assistants`
- GET/PATCH/DELETE `/assistants/{assistant_id}`
- POST `/sessions`
- GET `/sessions`
- GET/PATCH/DELETE `/sessions/{session_id}`
- POST `/sessions/{session_id}/start`
- POST `/sessions/{session_id}/pause`
- POST `/sessions/{session_id}/resume`
- POST `/sessions/{session_id}/stop`
- GET `/sessions/{session_id}/timeline`
- POST `/sessions/{session_id}/share`
- DELETE `/sessions/{session_id}/share/{share_id}`
- POST `/sessions/{session_id}/export`

### Audio, screen and AI
- WebSocket `/api/v1/realtime/sessions/{session_id}/audio`
- POST `/sessions/{session_id}/transcript` (manual/import)
- POST `/sessions/{session_id}/screen-captures`
- POST `/sessions/{session_id}/assist` (manual question/context)
- POST `/responses/{response_id}/feedback`
- POST `/responses/{response_id}/pin`
- DELETE `/responses/{response_id}/pin`
- POST `/sessions/{session_id}/summarize`
- POST `/sessions/{session_id}/actions/extract`

### Knowledge
- GET/POST `/knowledge/collections`
- GET/PATCH/DELETE `/knowledge/collections/{collection_id}`
- POST `/knowledge/documents` (multipart)
- GET `/knowledge/documents/{document_id}`
- POST `/knowledge/documents/{document_id}/reindex`
- DELETE `/knowledge/documents/{document_id}`
- POST `/knowledge/search`
- GET/PATCH `/profiles/resume`

### Usage, settings and administration
- GET `/usage/summary`
- GET `/usage/ledger`
- GET/PATCH `/settings/preferences`
- GET `/settings/providers`
- POST `/settings/providers/test`
- GET `/admin/overview` (platform role only; metadata by default)
- GET `/admin/audit`
- POST `/account/export`
- DELETE `/account`

### Realtime event envelope
Every event includes `event_id`, `session_id`, `sequence`, `occurred_at`, `type`, and `payload`. Event types include `transcript.partial`, `transcript.final`, `question.detected`, `response.started`, `response.delta`, `response.completed`, `capture.status`, `usage.updated`, `session.warning`, `session.error`, and `session.stopped`. Validate with versioned JSON Schema; clients ignore unknown optional fields and reconnect using last acknowledged sequence.

### Standard error format
`{ "error": { "code": "TENANT_FORBIDDEN", "message": "You do not have access to this resource.", "request_id": "..." } }`
Never expose provider secrets, stack traces, raw prompts or another tenant's resource existence.

## 8. UI information architecture

### Public website
- Home, Product, Use cases, Features, Desktop download, Security & privacy, Pricing/usage, FAQ, Contact, Terms, Privacy.
- Brand system must be original; no HuddleMate logos, screenshots, copied copy or confusingly similar identity.

### Authenticated web app
- Overview
- Live Copilot
  - Interview
  - Meeting
  - Sales
  - Technical / Coding
  - Custom assistant
- Knowledge
  - Collections
  - Documents
  - Resume profile
- Sessions
  - Recent
  - Archived
  - Shared with me
- Insights
- Team
  - Members
  - Shared knowledge
  - Usage
  - Roles & permissions
- Settings
  - Profile
  - AI & providers
  - Audio & screen permissions
  - Appearance & shortcuts
  - Privacy & retention
  - Security / devices
- Admin (role-gated)
  - Platform health
  - Tenant directory
  - Usage metadata
  - Audit log
  - Provider status

### Desktop screens
- Sign-in / device authorization
- Session launcher
- Floating copilot
- Transcript drawer
- Knowledge context selector
- Capture-source selector and permission state
- Pinned responses
- Settings / shortcuts / theme / opacity
- Diagnostics / update status

### Core live workspace layout
- Left: session context, mode, selected knowledge, capture status.
- Center: transcript and detected question timeline.
- Right: generated response, evidence citations, style selector, pins and actions.
- Mobile web: review/history/knowledge/settings; live capture capability is browser/OS dependent and must be feature-detected.

## 9. Design system and branding workstream

- New product name, domain, logo and trademark screening are pending owner selection.
- Temporary internal codename only; do not publish “Project Nova” as customer-facing brand.
- Visual direction: premium, calm, high-contrast, polished productivity SaaS; avoid copying HuddleMate's exact layout, copy, iconography or palette.
- Shared tokens: color, typography, spacing, radius, elevation, motion, focus and semantic status.
- Components: app shell, navigation, command bar, session card, transcript row, response card, source chip, recording/capture indicator, usage meter, upload dropzone, data table, empty state, toast, modal, permission dialog.
- Accessibility and responsive behavior are acceptance criteria, not post-launch polish.

## 10. Phased delivery plan and implementation tasks

### Phase 0 — Audit and baseline (first)
- [ ] Inventory existing root FastAPI app, React web app, Electron app, migrations, tests, workflows and Render configuration.
- [ ] Run current CI and record baseline failures; do not overwrite user work.
- [ ] Map implemented features to this blueprint; mark complete/partial/missing with evidence.
- [ ] Verify current Render service and Neon configuration without changing production resources.
- [ ] Create architecture decision records and threat model.
- [ ] Select final brand/name/domain before public rebrand.

### Phase 1 — Foundation and commercial SaaS core
- [ ] Define versioned API/event schemas and shared TypeScript contracts.
- [ ] Establish Alembic migration baseline and PostgreSQL-first configuration; retain SQLite only for local tests.
- [ ] Implement tenant, membership, roles, invitations and tenant isolation.
- [ ] Harden auth: Argon2id migration, refresh-token rotation, revocation, verification, reset, optional MFA.
- [ ] Add object-storage adapter and document retention.
- [ ] Add audit events, request IDs, structured logs, metrics and health/readiness.
- [ ] Add entitlement and append-only usage-ledger abstractions (no payments).
- [ ] Add staging deployment and backup/restore test.

### Phase 2 — Web experience and desktop foundation
- [ ] Replace HELPU product identity only after brand approval.
- [ ] Build shared design tokens and responsive authenticated app shell.
- [ ] Complete desktop auth, secure IPC, settings, overlay controls, shortcut manager and signed packaging pipeline.
- [ ] Implement feature detection and clear platform capability matrix.
- [ ] E2E smoke tests for web and desktop.

### Phase 3 — Realtime audio and conversation state
- [ ] Normalize audio formats and chunk protocol.
- [ ] Build reconnecting WebSocket gateway with backpressure and sequence IDs.
- [ ] Add provider adapters and transcript partial/final events.
- [ ] Add conversation state, rolling summaries and speaker/source separation.
- [ ] Add explicit recording consent, retention and playback.
- [ ] Load test concurrent sessions and network interruptions.

### Phase 4 — AI orchestration and response quality
- [ ] Implement intent/question detection and manual trigger.
- [ ] Implement provider routing, streaming, cancellation and fallback.
- [ ] Add response styles and session modes.
- [ ] Add source-grounded answers, uncertainty and no-fabrication controls.
- [ ] Add prompt-injection tests and provider cost/latency telemetry.
- [ ] Evaluate answer relevance and latency using a versioned synthetic evaluation set.

### Phase 5 — Screen understanding
- [ ] Add explicit display/window/region capture flows.
- [ ] Add redaction and transient image processing.
- [ ] Add OCR/vision adapter and screen-context timeline.
- [ ] Add coding problem explanation, test generation and complexity analysis.
- [ ] Validate OS capture-exclusion behavior only on documented platforms; no stealth guarantees.

### Phase 6 — Knowledge intelligence
- [ ] Harden file validation, malware-scan integration and extraction.
- [ ] Add tenant-scoped chunking, embeddings, pgvector and lexical fallback.
- [ ] Add hybrid retrieval, source citations and re-index jobs.
- [ ] Add resume review, evidence map and profile versioning.
- [ ] Add collection permissions and retention/purge workflows.

### Phase 7 — Sessions and collaboration
- [ ] Add session timeline, summary, decisions and action items.
- [ ] Add pins, exports, replay and retention controls.
- [ ] Add expiring share links, participant roles and revocation.
- [ ] Add team workspace and shared knowledge.

### Phase 8 — Commercial operations
- [ ] Finalize entitlement policy and free allowance.
- [ ] Implement active-minute metering, idempotency and ledger reconciliation.
- [ ] Add admin support console with metadata-only access by default.
- [ ] Add abuse controls, rate limits, concurrency limits and feature flags.
- [x] Keep payment checkout and webhook processing disabled for the NOVA launch. Existing Stripe code is gated by NOVA_PAYMENTS_ENABLED=false; enabling it requires separate owner approval.

### Phase 9 — Production hardening and launch
- [ ] Complete threat model remediation and penetration-test checklist.
- [ ] Verify tenant isolation, backup restore, deletion and export.
- [ ] Load test realtime and ingestion pipelines.
- [ ] Sign/notarize desktop releases and test upgrade/rollback.
- [ ] Run accessibility, browser and OS compatibility matrix.
- [ ] Publish status page, privacy policy, terms, data map and support runbooks.
- [ ] Launch limited beta; expand only after quality and cost gates pass.

## 11. Test plan

### Unit
- Authentication/token rotation and password migration.
- Tenant authorization policy and role matrix.
- Metering/idempotency/pause-stop accounting.
- Transcript sequencing and duplicate handling.
- Context assembly, retrieval ranking and prompt injection isolation.
- File parsing, chunk boundaries, embedding versioning.
- Provider timeout/retry/fallback and structured output validation.

### Integration
- PostgreSQL migrations from clean DB and previous SQLite export.
- Tenant A cannot read/update/delete Tenant B sessions, documents, chunks, artifacts, usage, invitations or exports.
- WebSocket audio -> transcript -> question -> streamed response -> persisted timeline.
- Provider outage and rate-limit fallback.
- Object storage upload/download/delete and retention purge.
- Invitation accept/revoke and share-link expiry.
- Usage ledger reconciliation against active session seconds.

### End-to-end
- Register -> verify -> login -> create tenant -> start session -> stop -> view history.
- Upload resume/document -> review extracted facts -> ask contextual question -> inspect citations.
- Start microphone/system audio -> partial/final transcript -> response -> pin -> export.
- Select screen/window -> capture -> redact -> analyze -> delete.
- Desktop login -> overlay -> shortcut -> capture pause/stop -> logout.
- Team invite -> accept -> role restrictions -> revoke.
- Account export and deletion.
- Upgrade desktop app and recover after crash/network loss.

### Security / privacy
- IDOR and cross-tenant access.
- XSS, CSRF, SSRF, path traversal, MIME spoofing, zip bombs and oversized uploads.
- Refresh token replay and revoked device access.
- Secrets absent from logs, source maps, client bundle and crash reports.
- Prompt injection in documents, OCR text and transcripts.
- Consent enforcement and capture indicators.
- Data retention and verified deletion.
- Dependency, container and secret scanning.

### Release acceptance
- All P0 tests pass; no open critical/high security issue.
- Tenant-isolation suite passes.
- Migrations and rollback procedure verified.
- DB backup restore completed in staging.
- Web and desktop smoke tests pass on supported OS.
- Usage meter has no duplicate charge under retries.
- Capture stop reliably closes device streams and stops metering.
- Provider outages produce actionable, non-sensitive errors.
- Product claims match tested capabilities.

## 12. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Realtime latency/cost | Streaming, model routing, context compaction, budgets and evaluation |
| Cross-tenant leakage | Tenant-scoped repositories, RLS, policy tests and retrieval filters |
| Audio/screen permissions differ by OS | Capability matrix, explicit permissions and graceful fallback |
| Ephemeral Render storage | Neon + object storage; never persist customer data to ephemeral disk |
| Provider outages | Adapter abstraction, circuit breakers, retry budget and manual mode |
| Resume hallucinations | Evidence citations, confidence, user review and no unsupported claims |
| Copyright/trade dress | Independent name, brand, UI, copy, code and assets |
| Compliance and consent | Clear capture consent, retention, export, deletion and policy review |
| Scope explosion | Modular phases, P0/P1/P2 priorities and acceptance gates |

## 13. Existing repository facts and immediate next actions

The repository already contains substantial work:
- React + TypeScript + Vite web workspace under `apps/web`.
- FastAPI backend currently rooted at the repository level.
- Electron + React + TypeScript desktop source under `apps/desktop`.
- Existing auth, sessions, document extraction, resume intelligence, provider adapters, streaming, transcription, screenshot analysis, analytics and admin endpoints.
- Existing Windows desktop secure storage, floating overlay, shortcut and audio/screen capture paths.
- Current Render configuration is a free Docker web service; README explicitly warns the deployed beta uses ephemeral SQLite and is not suitable for durable customer data.
- README notes pgvector-backed indexing is not yet implemented and provider credentials are not configured in the public beta.

Immediate implementation sequence:
1. Run a code/CI/Render audit and create a feature parity matrix before modifying runtime code.
2. Identify current migration state and actual database configuration; do not infer production state from README alone.
3. Create a staging-only branch/deployment path and preserve the existing beta.
4. Implement Phase 1 tenant/security/database foundation behind migrations and tests.
5. Ask owner to confirm the final brand name, domain and public visual direction before customer-facing rebrand.

## 14. Definition of done

A feature is complete only when its UI, API, persistence, authorization, error handling, tests, telemetry and documentation work together. A button, mock screen, hard-coded response, local-only persistence or untested endpoint does not count as implementation. “Parity complete” is a measured checklist against the reference catalogue, with unsupported or unverified claims explicitly marked.
