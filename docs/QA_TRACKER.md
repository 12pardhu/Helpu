# HELPU QA Tracker

Updated: 2026-12-07

## Automated checks
| Check | Result | Evidence / notes |
|---|---|---|
| Backend syntax compilation | PASS | GitHub Actions compile step |
| Auth/session/document API tests | PASS | GitHub Actions test suite |
| Resume upload, extraction and user scoping | PASS | Added API test |
| Question detection and provider status | PASS | Added API test |
| Settings validation and analytics response | PASS | Added API test |
| Subscription endpoint reports no payment setup | PASS | Added API test |
| Transcription missing-key handling | PASS | Added API test |
| Intelligence utilities | PASS | Question classification, chunking, retrieval and resume extraction tests |
| Desktop TypeScript/Vite build | PASS | GitHub Actions desktop-build job on foundation commit; rerun after latest live-WebSocket changes |
| Live provider integration | BLOCKED | No AI/STT/vision credentials configured |
| Live WebSocket transcription | BLOCKED | Needs STT key and end-to-end device test |
| Screen analysis | BLOCKED | Needs vision provider key |
| Windows NSIS installer | NOT RUN | CI currently compiles renderer; Windows packaging/signing not run |
| Durable database restart test | BLOCKED | Free Render service uses ephemeral SQLite |

## Manual / production checks
| Check | Result | Evidence / notes |
|---|---|---|
| Render Docker build | PASS | Initial service build succeeded |
| Render deployment | PASS | Initial beta reached live |
| Health endpoint | PASS | Render logs show /health HTTP 200 |
| Homepage | PASS | Render logs show / HTTP 200 |
| Registration/login on deployed URL | NOT VERIFIED | Avoid creating public beta test users until durable DB is configured |
| Data survives redeploy | FAIL / KNOWN LIMITATION | SQLite on ephemeral Render filesystem |
| AI response on deployed URL | BLOCKED | API key absent |

## Risk register
| ID | Severity | Issue | State |
|---|---|---|---|
| HELPU-001 | Critical | Ephemeral database may lose beta data | Open; persistent PostgreSQL required |
| HELPU-002 | High | AI/STT/vision credentials absent | Blocked pending private configuration |
| HELPU-003 | High | Email verification/password reset/refresh tokens absent | Open |
| HELPU-004 | High | No Alembic migrations | Open |
| HELPU-005 | Medium | Lexical retrieval only; embeddings/pgvector absent | Open |
| HELPU-006 | Medium | Desktop packaging/signing and device compatibility unvalidated | Open |
| HELPU-007 | Medium | Retention preference stored but not enforced | Open |
| HELPU-008 | Medium | Subscription limits descriptive only, not enforced | Open |
