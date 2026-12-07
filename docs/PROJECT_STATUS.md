# HELPU Project Status

Updated: 2026-12-07

## Current milestone
Release-candidate foundation and first usable web/API workflow.

## Implemented in repository
- FastAPI application entry point (`helpu.py`) and health endpoint.
- SQLAlchemy persistence models for users, copilot sessions, messages, and documents.
- Registration/login with PBKDF2 password hashing and signed expiring bearer tokens.
- User-scoped session CRUD.
- PDF/DOCX/TXT/Markdown text extraction and user-scoped document storage.
- OpenAI-compatible AI completion adapter with explicit missing-key/provider errors.
- Interview, meeting, coding, document, and general system prompts.
- Basic responsive web shell.
- Dockerfile, Render Blueprint, and environment example.

## Not yet implemented
- Audio capture, streaming transcription, question detection, and desktop floating assistant.
- Windows Electron application and installer.
- Embeddings, vector search, robust RAG and source chunk citations.
- Email verification, password reset, refresh-token rotation, MFA, and rate limiting.
- Billing/payment webhooks, admin console, production analytics.
- Comprehensive automated security, integration, and end-to-end tests.

## Verification
- GitHub write access verified by a successful README commit.
- Release-candidate files committed to `main`.
- GitHub Actions CI passed for the committed release-candidate revision: Python compile check plus health, registration/login/profile, session CRUD, duplicate-registration, user-isolation, and document-upload tests. No production deployment has been performed.
- Production deployment not performed.
- AI provider integration is blocked until `OPENAI_API_KEY` is configured.
- Production persistence is blocked until a managed PostgreSQL `DATABASE_URL` is configured.

## Next actions
1. Add CI tests and run them against the committed revision.
2. Configure managed PostgreSQL and secrets.
3. Review and approve the Render deployment plan.
4. Run production smoke/security checks.
5. Continue V4.0 milestones for audio, transcription, desktop, RAG, billing, and admin.


## Free beta deployment (2026-12-07)
- Render service: `helpu-ksa1` (free plan), URL https://helpu-ksa1.onrender.com
- Deploy status: LIVE; `/health` returned HTTP 200 in Render application logs.
- Render Blueprint: `exs-dcbg0pfavr4c73d1tvqg`
- Uses generated `JWT_SECRET` and `ENVIRONMENT=production`.
- Uses isolated SQLite, not a shared project database. Render free filesystem is ephemeral; data durability is not guaranteed.
- AI provider key is not configured yet; add `OPENAI_API_KEY` privately in Render Dashboard to enable AI generation.
- Deployment region currently Oregon (Render default); a Singapore-region deployment can be considered later if latency warrants it.
