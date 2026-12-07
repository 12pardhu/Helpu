# HELPU Project Status

Updated: 2026-12-07

## Current milestone
Milestones 1–2 and significant foundations for milestones 3–17 have been implemented. The web beta is deployed. Windows desktop source and a build pipeline now exist. This is not yet the V4.0 acceptance-complete product.

## Live deployment
- URL: https://helpu-ksa1.onrender.com
- Render service: helpu-ksa1 (free plan)
- Health endpoint: /health
- Initial deployment and health check were verified by Render logs.
- Current deployment uses SQLite on Render's ephemeral filesystem. No durable database is attached. User data can be lost on restart or redeploy.
- Do not use the beta for important customer data until persistent PostgreSQL and migrations are configured.
- AI, speech and vision credentials are not configured in the service.

## Implemented in repository

### Backend and web
- FastAPI app and versioned /api/v1 routes.
- SQLAlchemy models for users, sessions, messages, documents, resumes, preferences, usage, email status/tokens and refresh tokens.
- Alembic initial schema migration and production startup migration command.
- Registration/login with PBKDF2 password hashing, signed expiring HMAC access tokens and rotating 30-day refresh tokens.
- Optional email verification and password-reset flows using hashed one-time tokens and Resend integration; verification can be enforced with REQUIRE_EMAIL_VERIFICATION.
- Account deletion with password confirmation and account-owned data cleanup.
- Per-process best-effort API rate limiting.
- User-scoped session CRUD, rename, title/type search filters and JSON export.
- User-scoped PDF/DOCX/TXT/Markdown document upload and deletion.
- Resume upload, conservative field extraction, review/edit and deletion.
- Persistent document chunks, lexical fallback retrieval and optional OpenAI/Gemini embedding vectors with cosine similarity; source labels included in answer context.
- Provider adapters for OpenAI-compatible, Anthropic and Gemini chat APIs, plus OpenAI/Gemini embeddings.
- AI request token usage records where returned by provider.
- Question classification API.
- OpenAI-compatible SSE response endpoint consumed progressively by web and desktop clients.
- Authenticated WebSocket chunk transcription using OpenAI-compatible transcription or Deepgram.
- Explicit screenshot analysis endpoint.
- Preferences, analytics, plan metadata and allowlisted admin overview panel/API.
- Meeting summary/action-item extraction endpoint.
- Alembic initial schema and document-chunk migrations, executed before production startup.
- Optional Resend email verification/password reset, rotating refresh tokens, account deletion and process-local rate limiting.
- Web workspace navigation for documents, resumes, analytics, settings and plans; explicit browser microphone/screen capture controls.

### Windows desktop
- Electron + React + TypeScript desktop app under apps/desktop.
- Secure Electron configuration: context isolation, sandbox, Node integration disabled, narrow preload bridge.
- OS-backed token encryption through Electron safeStorage.
- Main window and floating always-on-top assistant.
- Ctrl+Shift+H floating-window shortcut.
- User-triggered microphone/system-audio capture and WebSocket transcription.
- User-triggered screen/window selection and screenshot analysis.
- Desktop TypeScript/Vite build included in CI.

## Milestones still in progress
- Persistent PostgreSQL configuration and automated retention enforcement; Alembic initial migration scaffold now exists.
- Distributed rate limiting, full plan-based RBAC and further auth hardening.
- pgvector-backed indexing and query optimization; semantic retrieval currently stores embedding JSON in relational rows.
- Adaptive interview answer orchestration and richer streaming context management.
- Audio latency, reconnection and Windows system-audio compatibility validation.
- Complete admin console and user management.
- Payment provider, checkout and verified webhooks.
- Windows installer packaging/signing, auto-update and end-to-end desktop tests.
- Full security, privacy and performance review.

## Current blockers
1. Add a provider key privately in Render: AI_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY or GEMINI_API_KEY.
2. Add TRANSCRIPTION_API_KEY and choose TRANSCRIPTION_PROVIDER for speech-to-text.
3. Configure persistent PostgreSQL in DATABASE_URL before storing customer data.
4. Set ADMIN_EMAILS for restricted admin access.
5. Choose and configure a payment provider before paid checkout.

## Next actions
1. Configure persistent PostgreSQL without sharing another project's database and verify restart/redeploy durability; test migration from the deployed SQLite schema.
2. Add distributed rate limiting, refresh-token abuse monitoring and retention enforcement.
3. Implement pgvector embeddings and semantic retrieval.
4. Test real provider calls, streaming and audio latency with configured credentials.
5. Finish desktop installer and end-to-end test matrix.
6. Implement admin UI and real billing after provider credentials are supplied.
