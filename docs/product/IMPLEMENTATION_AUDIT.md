# Existing Repository Audit — Commercial Copilot

**Audit date:** 2026-12-11  
**Repository:** `12pardhu/Helpu`  
**Audited source branch:** `main`  
**Audited source commit:** `0ba02f00eee370a16d89621b074e31f544240803`  
**Working branch:** `feat/commercial-copilot-blueprint`

This is a source/configuration audit based on the repository documentation, workflow configuration, recent GitHub Actions metadata and Render service configuration. It is not a full source-code review, production penetration test or end-to-end runtime verification.

## 1. Existing assets worth preserving

| Area | Current evidence | Assessment |
|---|---|---|
| Web client | React + TypeScript + Vite under `apps/web` | Preserve and evolve |
| API | FastAPI app in root `helpu.py`, versioned API routes | Preserve; modularize incrementally |
| Desktop | Electron + React + TypeScript under `apps/desktop` | Preserve; strengthen cross-platform packaging |
| Authentication | Registration/login, PBKDF2 password hashes, signed access tokens, rotating refresh tokens described in project status | Partial foundation; harden and test |
| Sessions | User-scoped session CRUD, export, retention preferences | Preserve; extend to multi-tenant |
| Knowledge | PDF/DOCX/TXT/Markdown extraction, chunking, lexical retrieval and optional embeddings | Preserve; implement tenant-aware pgvector/hybrid retrieval |
| Resume intelligence | Conservative extraction and structured analysis with human review | Preserve; strengthen evidence mapping |
| AI providers | OpenAI-compatible, Anthropic and Gemini adapters | Preserve; add robust streaming and provider policy |
| Audio | Authenticated WebSocket chunk transcription described in README | Needs source-level and live provider validation |
| Screen | Explicit screenshot/window capture and vision endpoint described | Preserve; add redaction and lifecycle controls |
| Admin/analytics | Usage, plan metadata, analytics and allowlisted admin overview | Partial; RBAC and audit coverage needed |
| CI | Backend, web build, desktop build, Windows installer, macOS package jobs | Good base; latest run still executing at audit time |

## 2. Confirmed deployment configuration

Render service `helpu-ksa1`:
- URL: https://helpu-ksa1.onrender.com
- Repository: `12pardhu/Helpu`
- Branch: `main`
- Runtime: Docker web service
- Plan: Free
- Region: Oregon
- Auto-deploy: disabled
- Health check: `/health`

The README and QA tracker explicitly warn that the beta has used SQLite on Render's ephemeral filesystem and is not a durable customer-data environment. The current service configuration was inspected, but environment variable values and customer data were not read. No production database migration, environment mutation, deployment or restart was performed during this audit.

**Gate:** do not onboard real customers until durable PostgreSQL, object storage, backup/restore and retention/deletion behavior are configured and verified.

## 3. CI status observed

Latest source release commit: `0ba02f00eee370a16d89621b074e31f544240803`.

GitHub Actions run `48681078234`, workflow `HELPU CI`, run number 435:
- Web build: success
- Desktop build: success
- Backend: in progress at audit time
- Windows installer: in progress at audit time
- macOS package: in progress at audit time

Earlier run `48650687266` completed successfully, but it is not a substitute for the newest commit. Recheck run 435 before treating the latest source as green.

## 4. Documentation inconsistencies requiring reconciliation

The repository has multiple status documents with different update dates and claims:
- README describes authenticated chunked WebSocket transcription and current desktop capture flows.
- `docs/PROJECT_STATUS.md` has an older update date and lists some later capabilities as still in progress.
- `docs/ARCHITECTURE.md` and `apps/desktop/README.md` describe older limitations, including non-incremental transcription and missing desktop overlay behavior.
- `docs/QA_TRACKER.md` records an older successful CI baseline and warns later source changes were not fully revalidated at that time.

These conflicts mean feature claims must be checked against source and tests. Do not mark a feature as complete based only on one README.

## 5. Initial parity matrix

Status values: **Documented** = described in current repository docs; **Partial** = some foundation exists but acceptance criteria are incomplete; **Not verified** = needs source/runtime evidence.

| Reference capability | Current repo status | Next validation |
|---|---|---|
| Web app + account workspace | Documented | E2E account flow and tenant design |
| Desktop companion | Documented / Partial | Verify overlay, window controls, installers, supported OS |
| Always-on-top window | Documented | Runtime test on Windows/macOS |
| Adjustable opacity/themes | Not verified | Inspect settings and main-process window controls |
| Keyboard shortcuts | Documented | Conflict handling and user customization |
| Live transcription | Documented / Not verified | Validate actual incremental audio stream and provider response |
| Listens to both sides | Partial | Separate mic/system tracks, timestamps and source labels |
| Real-time AI responses | Partial | Verify streaming in web and desktop; measure latency |
| Context-aware response styles | Documented / Partial | Validate STAR, concise, technical, custom styles |
| Resume and document knowledge | Documented | Validate evidence citations, retrieval quality and ACL |
| Screen understanding | Documented / Partial | Validate capture picker, OCR, vision and redaction |
| Coding support | Partial | Test code/problem extraction, complexity and edge cases |
| Session history/transcripts | Documented | Validate retention, delete/export and pagination |
| Audio recording/playback | Not verified | Confirm consent, storage and playback lifecycle |
| Pinned responses | Not verified | Verify web and desktop persistence |
| Session sharing/collaboration | Not verified | Design and implement role-based sharing |
| Multi-language | Not verified | Define supported languages and test quality |
| Teams/shared credits | Partial | Implement tenant membership and usage ledger |
| Usage metering | Partial | Reconcile active seconds, pause/stop and retries |
| Entitlements/quotas | Partial | Centralize policy; payments excluded |
| Platform admin/audit | Partial | RBAC, audit events and metadata-only support access |
| Security/privacy operations | Partial | Threat model, RLS, deletion, backup/restore, security tests |
| macOS distribution | CI packaging configured | Verify current run, signing/notarization and runtime |
| Mobile | Not verified | Treat mobile as responsive web first; native app not in current scope |

## 6. P0 work items before feature expansion

1. **Baseline source audit:** inspect actual routes, SQLAlchemy models, Alembic revisions, service modules, web routes/components, Electron main/preload/renderer, tests and dependency manifests.
2. **Resolve CI:** wait for latest workflow run; diagnose any failure before major refactors.
3. **Data durability:** provision or attach a dedicated Neon PostgreSQL database only after explicit approval; validate migration and backup/restore. Do not reuse another project's database.
4. **Tenant isolation:** add tenant context and tests before shared-team functionality.
5. **Auth hardening:** evaluate PBKDF2 migration to Argon2id, refresh-token rotation/revocation, rate limiting and session/device controls.
6. **Capture verification:** test actual audio chunking, system-audio support, screen capture and stop behavior on supported OS.
7. **Parity acceptance:** turn every reference feature into a testable acceptance criterion and label unverified capabilities honestly.

## 7. Guardrails for implementation

- Work on the feature branch; do not overwrite `main`.
- Preserve the existing Render beta until a staging replacement is verified.
- No production deployment, database mutation, secret changes, or paid infrastructure creation without explicit approval.
- Do not copy HuddleMate source, brand, assets, proprietary copy or private behavior.
- Do not implement anti-cheat bypass, process concealment or claims of undetectability.
- No payment collection or payment-provider integration in the current scope.
- Final product name/domain and customer-facing rebrand are pending owner confirmation.


## NOVA follow-up audit correction

A deeper read of `docs/PHASE10_HUDDLEMATE_PARITY.md` and the current source shows that the repository already contains more Phase 10 functionality than older status documents suggest: visible opt-in continuous screen sampling, structured coding response guidance, usage allowances, credit-ledger code, Stripe webhook idempotency, team document/session sharing, collaboration events, and macOS packaging workflow. These are implemented foundations, not proof of production readiness; the Phase 10 document still lists E2E, provider, device and production persistence verification as open gates.

The existing Teams + TeamMember model provides team membership and explicit sharing, but does not yet constitute a fully generalized tenant/workspace model for all records. The NOVA architecture must formalize tenant boundaries and verify every route, WebSocket, background job, document chunk, usage record and artifact before broad commercial multi-tenancy is claimed.

Payments are explicitly excluded from the NOVA launch. Server-side checkout and webhook handlers now require `NOVA_PAYMENTS_ENABLED=true` in addition to provider credentials; the default is false, and Render Blueprint configuration sets it to false. This branch does not deploy or change production secrets.
