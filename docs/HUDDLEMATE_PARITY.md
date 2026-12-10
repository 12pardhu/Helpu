# HELPU — HuddleMate Feature-Parity Inventory

Last reviewed: 2026-12-10

This inventory is based on HuddleMate's public product pages, not its private source code or internal systems:
- https://huddlemate.ai/features
- https://huddlemate.ai/
- https://huddlemate.ai/ai-interview-assistant

"Parity" means implementing equivalent user-facing outcomes in HELPU, not copying HuddleMate branding, source code, assets, or proprietary implementation.

## Publicly advertised HuddleMate capabilities

| Capability | HuddleMate public description | HELPU status | Implementation / acceptance work |
|---|---|---|---|
| Real-time AI assistance | Contextual answers during live conversations | Partial | Text copilot exists; complete end-to-end low-latency live audio -> question detection -> grounded answer path and latency tests |
| Live transcription | Conversation transcription | Partial | Browser/Electron capture and WebSocket transcription scaffolding exist; configure provider, test reconnects, device coverage and latency |
| Screen-aware answers | Screen context detection and screen analysis | Partial | User-selected screenshot analysis exists; configure/test vision provider and connect visual context to copilot prompt |
| Custom knowledge | Resume, JD, notes and other document uploads | Partial | Resume and document uploads/retrieval exist; improve extraction, source citations, relevance and multi-document controls |
| Interview copilot | Behavioral, technical and role-specific support | Partial | Interview mode exists; build adaptive interview workflow, role/JD context and grounded STAR answer modes |
| Meeting copilot | Meeting support and summaries | Partial | Meeting mode and summary endpoint exist; build live transcript workspace, speaker/action-item review and saved recording/transcript lifecycle |
| Sales/custom assistant | Reusable assistants for different meeting types | Partial | Modes exist; add user-defined assistants with reusable instructions and knowledge collections |
| Response styles | Short, detailed, STAR and custom response formats | Partial | Response-style selector exists; add explicit STAR/concise presets and ensure mode changes apply consistently |
| Full conversation context | Uses surrounding conversation and follow-ups | Partial | Recent-context question classification exists; improve rolling context, speaker turns and follow-up resolution |
| Session history | Past transcripts and performance/session details | Partial | Session CRUD and history exist; add richer session detail, transcript playback and review analytics |
| Audio recording | Record sessions for later review | Partial | Audio capture/transcription exists; no complete saved audio recording/playback lifecycle |
| Floating desktop companion | Always-on-top assistant | Partial | Electron floating assistant exists; finish Windows validation and improve controls |
| Keyboard shortcuts | Shortcut-driven operation | Partial | Web now supports Ctrl/⌘+Enter to send and Ctrl/⌘+Shift+N for new session; desktop shortcut coverage remains |
| Pin responses | Pin generated responses | Partial | Web pinned response persists locally; desktop pinning and account/session sync remain |
| Adjustable transparency | Control overlay opacity | Not implemented | Add user-controlled opacity to Electron floating window and verify readability/accessibility |
| Multiple themes | Light, dark and default themes | Partial | Dark theme is implemented; add selectable light/system themes and persist preference |
| Invisible during screen sharing | Overlay hidden while sharing | Excluded by design | HELPU will provide clear privacy controls and user-visible capture indicators, not stealth intended to conceal AI assistance from interviewers or bypass platform rules |
| Hidden from task manager/dock / "undetectable" | Hide app presence and evade detection | Excluded by design | No process-hiding, task-manager evasion or deceptive concealment features |
| Trial session / free minutes | Limited free usage per hour | Not implemented | Add transparent trial allowance and usage meter only after reliable server-side usage accounting |
| Pay-per-use credits | Purchase assist minutes; unused minutes do not expire | Not implemented | Requires billing provider, ledger, idempotent webhooks, refunds and account balance controls |
| Team / enterprise support | Invite members and share organization credits | Not implemented | Requires organization model, roles, invitations, shared billing and audit controls |
| Session sharing | Collaborate on a session in real time | Not implemented | Add explicit owner permissions, share links, revocation and real-time collaboration |
| Mobile availability | Public comparison mentions mobile support | Partial | Responsive web UI exists; dedicated mobile UX and device capture support need platform validation |
| Multi-language support | Major languages | Partial | AI provider may support multiple languages; no product-level language selector/localized UI or tested language matrix |
| All meeting platforms | On-device capture without a meeting bot | Partial | Browser/Electron capture is platform-agnostic in concept; validate OS and conferencing app compatibility |

## HELPU implementation already present

- React + TypeScript web application and Electron desktop client.
- FastAPI backend and PostgreSQL support.
- Registration/login, sessions, documents, resumes, settings and analytics.
- Gemini provider adapter and authenticated provider diagnostics.
- Text copilot, response styles, document/resume context, meeting summaries.
- Browser/Electron microphone and system-audio capture scaffolding.
- WebSocket transcription scaffolding and screen screenshot analysis endpoint.
- Electron floating always-on-top assistant and shortcut foundation.
- Candidate onboarding checklist, pinned web response and web keyboard shortcuts added in this milestone.

## Delivery sequence

1. Candidate experience: onboarding, copilot workspace, clear errors, accessibility and responsive behavior.
2. Core answer quality: resume/JD grounding, STAR/concise formats, follow-up context and source references.
3. Live experience: speech provider configuration, low-latency transcription, question detection, screen context and reconnect behavior.
4. Desktop companion: overlay controls, opacity, pinning, shortcuts, Windows installer and device validation.
5. Session lifecycle: complete session detail, transcript/audio retention and playback, sharing with permission controls.
6. Product settings: themes, language selection and user-defined assistants.
7. Usage and business features: server-side quotas, trial minutes, pay-per-use credits, organization accounts and billing.
8. Release gates: end-to-end candidate tests, privacy/security review, accessibility, performance and production monitoring.

## Release policy

A capability is not marked complete just because a button or screen exists. It must have a working backend path where needed, automated coverage, and a documented manual acceptance test on the target platform. Provider-dependent capabilities remain blocked until the required provider is configured and a real request succeeds.
