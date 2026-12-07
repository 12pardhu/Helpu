# HELPU Bug Tracker

| ID | Severity | Defect / risk | Root cause | Current status |
|---|---|---|---|---|
| HELPU-001 | Critical | Beta data may disappear after restart/redeploy | Free Render filesystem is ephemeral and app currently uses SQLite | Open; configure durable PostgreSQL |
| HELPU-002 | High | AI requests return provider-not-configured | No AI provider secret configured in Render | Expected configuration blocker |
| HELPU-003 | High | Speech transcription unavailable in beta | No STT provider key configured | Expected configuration blocker |
| HELPU-004 | High | Vision analysis unavailable in beta | No vision-compatible provider key configured | Expected configuration blocker |
| HELPU-005 | High | Account recovery flows unavailable | Email verification/reset and refresh-token flows not implemented | Open |
| HELPU-006 | Medium | Document search is not semantic | Current retrieval ranks lexical chunks; no embeddings or pgvector | Planned |
| HELPU-007 | Medium | Retention settings do not delete old records | Preference persistence exists; retention worker absent | Open |
| HELPU-008 | Medium | Free/Pro/Premium entitlements are not enforced | Payment/entitlement service not implemented | Open |
| HELPU-009 | Medium | Desktop system audio support may vary | Depends on Windows, Chromium capture picker, device and driver support | Requires Windows device test |
| HELPU-010 | Medium | Windows installer is not signed or auto-updated | Packaging/release pipeline incomplete | Open |
