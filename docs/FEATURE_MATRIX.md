# HELPU Feature Matrix

Status meanings: Implemented = code exists and relevant automated/local tests pass; Partial = some usable behavior exists but acceptance requirements remain; Blocked = needs credentials, durable infrastructure or platform validation; Not implemented = no working implementation yet.

| Feature | Status | Evidence / remaining work |
|---|---|---|
| HELPU branding and web shell | Partial | Working responsive shell; full design system and light theme need work |
| Registration and login | Partial | PBKDF2 + signed access tokens and rotating refresh tokens; production hardening remains |
| Roles and authorization | Partial | User isolation; admin allowlist via ADMIN_EMAILS; full role/plan RBAC absent |
| Dashboard | Partial | Summary API and recent session view |
| Interview Copilot | Partial | Text answer generation via configured provider; adaptive follow-up flow incomplete |
| Meeting Copilot | Partial | Meeting mode and summary/action-item extraction API; live meeting workspace and transcript controls need more work |
| Coding Assistant | Partial | Coding prompt mode; no sandboxed code execution |
| Document upload/extraction | Implemented | PDF/DOCX/TXT/MD extraction, account-scoped records and deletion |
| Knowledge retrieval | Partial | Persistent chunks; optional OpenAI/Gemini embeddings with cosine ranking and lexical fallback; no pgvector index yet |
| Resume Intelligence | Partial | Upload, heuristic extraction, review/edit and resume context; varied-format QA remains |
| AI provider abstraction | Implemented (live untested) | OpenAI-compatible, Anthropic and Gemini chat plus OpenAI/Gemini embeddings; beta has no provider credentials |
| AI streaming | Partial | OpenAI-compatible SSE endpoint consumed by web and desktop; provider scope is limited |
| Question detection | Partial | Deterministic direct-question/category classifier; no robust context model or duplicate suppression |
| Microphone capture | Partial | Explicit browser/Electron permission and chunk upload |
| System audio capture | Partial | Electron display-audio picker integration; Windows device validation pending |
| Speech-to-text | Blocked | OpenAI-compatible Whisper or Deepgram adapter; no provider key configured |
| Live audio WebSocket | Partial | Authenticated chunks return transcript events; latency/reconnect testing pending |
| Floating desktop assistant | Partial | Electron always-on-top window and hotkey; no third-party app overlay/injection |
| Screen intelligence | Blocked | Explicit screenshot endpoint and desktop selection UI; vision key absent |
| Session history | Partial | Create/list/read/delete/rename/export and title/type filters; duration/retention incomplete |
| Usage analytics | Partial | Session/request/token counts; monthly charts and quota enforcement incomplete |
| User settings | Partial | Theme/language/retention preferences stored; enforcement and audio device settings incomplete |
| Subscription plans | Partial | Free/Pro/Premium metadata only; no checkout or entitlement enforcement |
| Payment integration | Not implemented | Needs provider, credentials and verified webhooks |
| Admin console | Partial | Allowlisted overview panel and API; no full user-management workflows |
| PostgreSQL persistence | Blocked | SQLAlchemy supports PostgreSQL URL; deployed free beta uses ephemeral SQLite |
| Database migrations | Partial | Alembic initial schema and document-chunk revisions run in Docker startup/CI; production Postgres upgrade path still needs validation |
| Security controls | Partial | Password hashing, access/refresh tokens, optional email verification/reset, account deletion, per-process rate limiting, ownership checks and safe Electron IPC; distributed controls remain open |
| Windows desktop build | Partial | TypeScript/Vite build in CI; NSIS installer, signing and update flow not validated |
| Automated tests | Partial | Backend/API/intelligence tests and desktop compile job; no live provider or E2E desktop suite |
| Deployment | Partial | Free Render beta live; durable database and provider secrets required |
