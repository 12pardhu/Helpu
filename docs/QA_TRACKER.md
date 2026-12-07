# HELPU QA Tracker

Updated: 2026-12-07

## Automated checks

| Check | Result | Evidence / notes |
|---|---|---|
| Python syntax compilation | PASS | Backend job in GitHub Actions run 47899855003 |
| Alembic migrations on clean SQLite test DB | PASS | Backend job in run 47899855003 |
| Backend API test suite | PASS | Backend job in run 47899855003; includes auth, account scoping, resume extraction, AI provider readiness, AI resume analysis, RAG chunk indexing, meeting summary failure handling |
| Docker image build | PASS | Backend job in run 47899855003 |
| Desktop TypeScript/Vite production build | PASS | Desktop job in run 47899855003 |
| Windows NSIS installer packaging | PASS | Windows job in run 47899855003; artifact ID 16094009442 |
| Inline web JavaScript syntax check | PENDING | Added to CI; awaiting next completed workflow run |
| Security response-header regression tests | PENDING | Added after run 47899855003; awaiting next completed workflow run |
| Streamed RAG source metadata | PENDING | Added after run 47899855003; awaiting next completed workflow run |
| Live AI provider integration | BLOCKED | Requires a private provider API key and a real account test |
| Live speech transcription | BLOCKED | Requires STT credentials and microphone/system-audio testing |
| Live vision analysis | BLOCKED | Requires vision credentials and real screenshot testing |
| Email verification/password-reset delivery | BLOCKED | Requires Resend API key and verified sender |
| Durable database/restart test | BLOCKED | Live Render beta still uses SQLite on ephemeral filesystem |

## Manual / production checks

| Check | Result | Evidence / notes |
|---|---|---|
| Initial Render Docker deployment | PASS | Initial deployment reached live |
| Initial homepage and health endpoint | PASS | Render logs recorded HTTP 200 |
| Latest code deployed to Render | NOT VERIFIED | Auto-deploy for the current commit has not yet been confirmed |
| Registration/login on public beta | NOT VERIFIED | Avoid creating customer accounts until durable DB is attached |
| Data survives restart/redeploy | FAIL / KNOWN LIMITATION | SQLite on ephemeral Render filesystem |
| Real AI answer from deployed beta | BLOCKED | No provider key configured |
| Signed Windows installer | NOT RELEASED | Installer artifact builds; code signing, distribution and end-user device testing remain |

## Risk register

| ID | Severity | Issue | State |
|---|---|---|---|
| HELPU-001 | Critical | Ephemeral database can lose user data | Open; attach a separate persistent database before customer use |
| HELPU-002 | High | AI, speech, vision and email provider credentials absent | Blocked pending private configuration |
| HELPU-003 | High | Rate limiting is process-local, not distributed | Open; Redis/managed rate limiter required for multi-instance production |
| HELPU-004 | High | Full security/privacy/performance review not completed | Open |
| HELPU-005 | Medium | RAG embeddings stored as JSON in SQL rows; pgvector not enabled | Open; lexical fallback and optional vector cosine ranking are implemented |
| HELPU-006 | Medium | Desktop installer is unsigned and not device-validated | Open |
| HELPU-007 | Medium | Transcript retention preference is stored but automated purge is not complete | Open |
| HELPU-008 | Medium | Subscription plans are descriptive; billing and enforcement are not enabled | Open |
