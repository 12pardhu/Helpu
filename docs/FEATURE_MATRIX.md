# HELPU Feature Matrix

| Feature | Status | Notes |
|---|---|---|
| Responsive web shell | Partially implemented | Basic app shell and authentication controls |
| Registration/login | Implemented, not fully tested | PBKDF2 hashes and signed bearer token |
| Email verification/password reset | Not implemented | |
| Persistent users/sessions/messages | Partially implemented | SQLAlchemy; production PostgreSQL still required |
| Session history CRUD | Partially implemented | User-scoped list/create/delete |
| AI provider adapter | Implemented, not fully tested | OpenAI-compatible chat completions; requires server key |
| Interview assistance | Partially implemented | Prompt mode only; no live listening |
| Meeting assistance | Partially implemented | AI prompt mode; no transcription/meeting capture |
| Coding assistant | Partially implemented | AI prompt mode |
| Resume/document upload | Partially implemented | PDF/DOCX/TXT/MD extraction and storage |
| Document Q&A | Partially implemented | Document IDs can be supplied to AI endpoint; no embeddings/vector RAG |
| Live audio/transcription | Not implemented | |
| Question detection | Not implemented | |
| Windows desktop assistant | Not implemented | |
| Screen intelligence | Not implemented | |
| Usage analytics | Not implemented | |
| Admin console | Not implemented | |
| Subscription/billing | Not implemented | |
| Docker/Render configuration | Implemented, not deployed | Requires production DB and secrets |
| Security hardening | Partially implemented | Further rate limiting, CSRF/session strategy, audit and security testing required |
