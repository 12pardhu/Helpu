# HELPU Feature Matrix

Status meanings: Implemented = code exists and relevant automated/local tests pass; Partial = some usable behavior exists but acceptance requirements remain; Blocked = needs credentials, durable infrastructure or platform validation; Not implemented = no working implementation yet.

| Feature | Status | Evidence / remaining work |
|---|---|---|
| HELPU branding and web shell | Partial | Working responsive shell; full design system and light theme need work |
| Registration and login | Partial | PBKDF2 + signed expiring tokens; no email verification, refresh rotation or password reset |
| Roles and authorization | Partial | User isolation; admin allowlist via ADMIN_EMAILS; full role/plan RBAC absent |
| Dashboard | Partial | Summary API and recent session view |
| Interview Copilot | Partial | Text answer generation via configured provider; adaptive follow-up flow incomplete |
| Meeting Copilot | Partial | Meeting prompt mode; live meeting workspace, summaries and action-item UI incomplete |
| Coding Assistant | Partial | Coding prompt mode; no sandboxed code execution |
| Document upload/extraction | Implemented | PDF/DOCX/TXT/MD extraction, account-scoped records and deletion |
| Knowledge retrieval | Partial | Ranked lexical chunks with source labels; no embeddings, pgvector or semantic search |
| Resume Intelligence | Partial | Upload, heuristic extraction, review/edit and resume context; varied-format QA remains |
| AI provider abstraction | Implemented (live untested) | OpenAI-compatible, Anthropic and Gemini adapters; beta has no provider credentials |
| AI streaming | Partial | SSE backend endpoint for OpenAI-compatible provider; clients still use non-streaming route |
| Question detection | Partial | Deterministic direct-question/category classifier; no robust context model or duplicate suppression |
| Microphone capture | Partial | Explicit browser/Electron permission and chunk upload |
| System audio capture | Partial | Electron display-audio picker integration; Windows device validation pending |
| Speech-to-text | Blocked | OpenAI-compatible Whisper or Deepgram adapter; no provider key configured |
| Live audio WebSocket | Partial | Authenticated chunks return transcript events; latency/reconnect testing pending |
| Floating desktop assistant | Partial | Electron always-on-top window and hotkey; no third-party app overlay/injection |
| Screen intelligence | Blocked | Explicit screenshot endpoint and desktop selection UI; vision key absent |
| Session history | Partial | Create/list/read/delete/rename/export; search/filter/duration/retention incomplete |
| Usage analytics | Partial | Session/request/token counts; monthly charts and quota enforcement incomplete |
| User settings | Partial | Theme/language/retention preferences stored; enforcement and audio device settings incomplete |
| Subscription plans | Partial | Free/Pro/Premium metadata only; no checkout or entitlement enforcement |
| Payment integration | Not implemented | Needs provider, credentials and verified webhooks |
| Admin console | Partial | Protected overview API only; no admin frontend or full user management |
| PostgreSQL persistence | Blocked | SQLAlchemy supports PostgreSQL URL; deployed free beta uses ephemeral SQLite |
| Database migrations | Not implemented | Alembic migrations need to be added and exercised |
| Security controls | Partial | Password hashing, signed tokens, ownership checks, safe Electron IPC; rate limits, email flows and deletion open |
| Windows desktop build | Partial | TypeScript/Vite build in CI; NSIS installer, signing and update flow not validated |
| Automated tests | Partial | Backend/API/intelligence tests and desktop compile job; no live provider or E2E desktop suite |
| Deployment | Partial | Free Render beta live; durable database and provider secrets required |
