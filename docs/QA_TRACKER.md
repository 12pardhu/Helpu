# HELPU QA Tracker

Updated: 2026-12-07

## Latest successful full CI run

- Run: https://github.com/12pardhu/Helpu/actions/runs/47899855003
- Tested commit: 31eed606
- Backend tests: 26 passed
- Alembic migration check: PASS (at that revision, initial + document-chunk revisions)
- Docker image build: PASS
- Desktop TypeScript/Vite build: PASS
- Windows NSIS installer build: PASS; artifact ID 16094009442, named helpu-windows-installer
- The Windows artifact is an unsigned beta installer and was built from commit 31eed606, not the latest main commit.

## Current source test inventory

The repository currently contains 35 test functions across API, account security, intelligence, embeddings and provider-selection modules. Several tests and features were added after the latest successful CI run. Current GitHub Actions runs for later commits have reported startup_failure before jobs were created; the newest source has therefore not yet been revalidated by a complete CI run.

## Automated checks

| Check | Latest known result | Notes |
|---|---|---|
| Backend API/auth/session/document tests | PASS on tested commit | 26-test successful run |
| Email verification/password reset/refresh rotation/account deletion | PASS on tested commit | Some latest account/profile changes added after tested commit |
| Semantic retrieval utilities | PASS on tested commit | Latest document embedding/reindex additions need fresh CI |
| User plan assignment and admin plan management | NOT YET VERIFIED | Added after latest successful CI |
| Session retention and transcript privacy preferences | NOT YET VERIFIED ON LATEST COMMIT | Code and tests added after earlier checks |
| Alembic initial + document-chunk migration | PASS on tested commit | User-plan revision 0003 needs fresh CI |
| Docker image build | PASS on tested commit | Latest Dockerfile/code changes need fresh build |
| Desktop TypeScript/Vite build | PASS on tested commit | Latest auto-suggestion, microphone selector and meeting summary changes need fresh build |
| React web TypeScript/Vite build | PENDING | Added after last successful CI; separate web-build job is configured |
| Production Docker with React bundle | PENDING | New multi-stage Dockerfile not yet deployed or validated by a fresh run |
| Electron main/preload syntax | PENDING | Added to later workflow revision |
| Windows NSIS installer | PASS on tested commit | Latest custom-protocol and desktop changes need a new installer |
| Live AI provider integration | PENDING REAL REQUEST | Gemini chat key is configured for the Render service; verify a real streamed response against the live deployment |
| Live STT/WebSocket integration | BLOCKED / PENDING CONFIGURATION | Requires TRANSCRIPTION_API_KEY and a configured OpenAI-compatible or Deepgram provider; web live capture is now wired to the authenticated WebSocket |
| Screen vision/OCR integration | BLOCKED | No vision provider credentials configured |
| Persistent DB restart test | BLOCKED | Free Render service uses ephemeral SQLite |

## Manual / production checks

| Check | Result | Evidence / notes |
|---|---|---|
| Initial Render Docker build/deploy | PASS | Initial beta reached live |
| Health endpoint | PASS | Render logs showed /health HTTP 200 |
| Homepage | PASS | Render logs showed / HTTP 200 |
| Current latest code on Render | NOT DEPLOYED/VERIFIED | Live service has not yet been confirmed on latest main commit |
| Data survives redeploy | FAIL / KNOWN LIMITATION | SQLite on ephemeral Render filesystem |
| AI response on deployed URL | BLOCKED | API key absent |

## Risk register

| ID | Severity | Issue | State |
|---|---|---|---|
| HELPU-001 | Critical | Beta data may disappear after restart/redeploy | Open; persistent PostgreSQL required |
| HELPU-002 | High | AI/STT/vision credentials absent | Blocked pending private configuration |
| HELPU-003 | High | Distributed rate limiting and access-token revocation absent | Open |
| HELPU-004 | High | Production PostgreSQL migration path not verified | Open |
| HELPU-005 | Medium | pgvector is not used; vectors are JSON in SQL rows | Open |
| HELPU-006 | Medium | Desktop device compatibility and latest installer not verified | Open |
| HELPU-007 | Medium | Uploaded document retention policy not implemented | Open |
| HELPU-008 | Medium | Payment checkout/webhooks and plan quotas not implemented | Open |


## Deployment alignment
- Confirmed live Render commit: `0e38238cf3e853582c15bc6b57b047df83e87e36` at https://helpu-ksa1.onrender.com.
- Latest source commit recorded at this update: `af7902c2ac9a717d61c0f9ecd185d6a97d0b8580`.
- The live image does not yet include the new React build stage. A free Blueprint sync is prepared and awaiting explicit user approval.
- No AI, STT, vision, embedding or Resend secrets have been supplied to the Render service; these integrations cannot be live-verified yet.
