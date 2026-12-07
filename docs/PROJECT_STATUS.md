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
- AI, speech, vision and email credentials are not configured. Authenticated provider diagnostics and an AI connection-test endpoint are implemented; real provider validation still requires private credentials.

## Implemented in repository

### Backend and web
- FastAPI app and versioned /api/v1 routes.
- React + TypeScript + Vite web client under apps/web, bundled into the production Docker image and served by FastAPI.
- SQLAlchemy models for users, sessions, messages, documents, resumes, preferences, usage, email status/tokens and refresh tokens.
- Alembic initial schema migration and production startup migration command.
- Registration/login with PBKDF2 password hashing, signed expiring HMAC access tokens and rotating 30-day refresh tokens.
- Optional email verification and password-reset flows using hashed one-time tokens and Resend integration; verification can be enforced with REQUIRE_EMAIL_VERIFICATION.
- Account deletion with password confirmation and account-owned data cleanup.
- Per-process best-effort rate limiting with stricter buckets for AI, transcription, vision, meeting-summary and resume-analysis endpoints; security response headers are added.
- User-scoped session CRUD, rename, title/type search filters and JSON export.
- User-scoped PDF/DOCX/TXT/Markdown document upload and deletion.
- Resume upload, conservative field extraction, review/edit and deletion; provider-backed structured resume analysis now extracts evidence, skills, projects, roles and gaps, and flags the result for human review.
- Persistent document chunks, lexical fallback retrieval and optional OpenAI/Gemini embedding vectors with cosine similarity; retrieved source filenames/chunk metadata are now included with streamed Copilot responses.
- Provider adapters for OpenAI-compatible, Anthropic and Gemini chat APIs, plus OpenAI/Gemini embeddings; provider readiness and authenticated AI connection-test endpoints added.
- AI request token usage records where returned by provider.
- Question classification API.
- OpenAI-compatible SSE response endpoint consumed progressively by web and desktop clients; Anthropic/Gemini use the non-streaming provider adapter.
- Authenticated WebSocket chunk transcription using OpenAI-compatible transcription or Deepgram.
- Explicit screenshot analysis endpoint.
- Preferences, analytics, plan metadata and allowlisted admin overview panel/API.
- Meeting summary/action-item extraction endpoint.
- Alembic initial schema and document-chunk migrations, executed before production startup.
- Optional Resend email verification/password reset, rotating refresh tokens, profile/password updates, account deletion and process-local rate limiting.
- Free/Pro/Premium plan assignment; super-admin-only plan changes and admin user list.
- Session retention enforcement and save_transcripts=false handling.
- Session title/type filters, per-model/daily/monthly analytics and AI model allowlisting.
- Optional semantic retrieval via OpenAI/Gemini embeddings with lexical fallback and document reindex API.
- Meeting summary/action-item extraction; desktop auto-suggestion for contextual live questions; microphone device selection.
- React web workspace navigation for copilot, documents, resumes, analytics, settings, plans and admin; browser microphone/system-audio/screen capture controls.

### Windows desktop
- Electron + React + TypeScript desktop app under apps/desktop.
- Secure Electron configuration: context isolation, sandbox, Node integration disabled, narrow preload bridge.
- OS-backed token encryption through Electron safeStorage.
- Main window and floating always-on-top assistant.
- Ctrl+Shift+H floating-window shortcut.
- User-triggered microphone/system-audio capture and WebSocket transcription.
- User-triggered screen/window selection and screenshot analysis.
- Desktop TypeScript/Vite build included in CI; Windows NSIS installer packaging succeeded in GitHub Actions run 47899855003 (artifact 16094009442; unsigned and time-limited).

## Milestones still in progress
- Persistent PostgreSQL configuration and automated retention enforcement; Alembic initial migration scaffold now exists.
- Distributed rate limiting, full plan-based RBAC and further auth hardening.
- pgvector-backed indexing and query optimization; semantic retrieval currently stores embedding JSON in relational rows.
- Adaptive interview answer orchestration and richer streaming context management.
- Audio latency, reconnection and Windows system-audio compatibility validation.
- Complete admin console, suspension controls, audit log and detailed billing/user management.
- Payment provider, checkout and verified webhooks.
- Windows installer signing, auto-update and end-to-end desktop tests.
- Full security, privacy and performance review; distributed rate limiting and access-token revocation remain open.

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
5. Rebuild the Windows installer from the latest commit and complete desktop end-to-end/device testing.
6. Implement admin UI and real billing after provider credentials are supplied.


## Deployment alignment (2026-12-07)
- Render free beta URL: https://helpu-ksa1.onrender.com
- Latest confirmed live Render deploy commit: `0e38238cf3e853582c15bc6b57b047df83e87e36`.
- Latest GitHub main commit at this update: `af7902c2ac9a717d61c0f9ecd185d6a97d0b8580`.
- The current live Render image predates the multi-stage Dockerfile that builds and serves the new React web client. The React client is in GitHub main but not confirmed live.
- A Render Blueprint sync plan (`exe-dcbglcvlot8c73bv9850`) would add only `AUTO_CREATE_TABLES` and `CORS_ORIGINS` to the existing free service and deploy the latest branch. It creates no new service/database and no paid resource. Awaiting user approval before applying.
