# HELPU — HuddleMate Feature-Parity Inventory

Last reviewed: 2026-12-11  
NOVA parity branch: `feat/commercial-copilot-blueprint`

This is an implementation comparison against HuddleMate's publicly advertised product capabilities, not its private source code or internal systems. Equivalent user outcomes are the goal; HELPU does not copy HuddleMate branding, assets, source code, or proprietary implementation.

## Verified in the repository

| Capability | HELPU implementation status | Notes / release gate |
|---|---|---|
| Live microphone capture | Implemented | User initiated; browser/Electron device permissions required |
| Live system-audio capture | Implemented | Depends on OS and selected source exposing an audio track |
| Live transcription | Implemented | Authenticated WebSocket; OpenAI-compatible or Deepgram provider must be configured |
| Automatic question detection | Implemented | Transcript segments classified with recent context |
| Automatic AI answers from detected questions | Implemented | Web Copilot auto-answer path; AI provider required |
| Screen-aware AI | Implemented | User-selected screenshot and new visible continuous-screen mode |
| Screenshot analysis | Implemented | Vision provider required; images are not persisted |
| Continuous screen understanding | Implemented in Phase 10 | Explicit start/stop, visible capture state, reduced frames sampled every 8 seconds |
| Coding interview support | Implemented | Structured problem/approach/code/edge-case/complexity/test response contract; no code execution sandbox |
| Embedding-based retrieval | Implemented | OpenAI/Gemini embedding adapters, cosine ranking, lexical fallback; provider key optional |
| Source references in AI responses | Implemented | Document/resume source metadata is returned to the Copilot |
| Floating desktop companion | Implemented | Electron main and floating windows |
| Adjustable overlay opacity | Implemented | Electron supports 55–100% opacity and always-on-top toggle |
| Desktop microphone/system-audio controls | Implemented | Actual device/OS runtime validation still required |
| Windows installer | Build implemented | CI builds NSIS installer; physical Windows acceptance pending |
| macOS installer | Phase 10 build added | CI builds unsigned DMG/ZIP for Intel and Apple Silicon; signing/notarization requires Apple Developer credentials |
| Team creation and invitations | Implemented in Phase 9 | Email-bound invitations; invitation email delivery provider is not yet wired |
| Shared team documents | Implemented in Phase 10 | Explicit sharing; team membership checked on read; shared files remain out of personal library |
| Shared team sessions | Implemented in Phase 10 | Viewer/editor permissions; owner/admin controls sharing |
| Real-time collaborative session events | Implemented in Phase 10 | Authenticated WebSocket, durable event log, REST resync endpoint, and 5-second client polling fallback for cross-instance updates; WebSocket push is process-local |
| Shared organization credits | Implemented in Phase 10 | Team credit ledger and explicit team-credit selection for live audio |
| Usage quota enforcement | Implemented in Phase 10 | Configurable monthly AI request limits and live-audio minute limits |
| Free trial minutes | Implemented in Phase 10 | Default free live-audio allowance is 30 minutes per calendar month; configurable |
| Pay-per-use credits | Implemented in Phase 10 | Credit ledger stores purchased audio seconds and debits live-audio overage |
| Payment checkout and webhooks | Implemented in Phase 10 | Stripe Checkout + signed webhook validation + idempotent event processing; disabled until credentials/price are configured |
| Full authenticated user journey | Pending manual verification | Automated API/build tests are not a substitute for a browser user journey |
| Real AI/speech/vision provider calls | Pending live configuration test | Requires real provider credentials and successful production requests |
| Windows device/runtime testing | Pending manual verification | Microphone, system audio, screen capture, overlay and installer behavior |
| macOS runtime/signing | Pending manual verification | Build packages are unsigned unless Apple signing/notarization credentials are supplied |

## Phase 10 configuration

Optional usage controls:
- `FREE_TRIAL_AUDIO_MINUTES` (default 30)
- `PRO_AUDIO_MINUTES` (default 3000)
- `PREMIUM_AUDIO_MINUTES` (default 10000)
- `FREE_MONTHLY_AI_REQUESTS` (default 100)
- `PRO_MONTHLY_AI_REQUESTS` (default 1000)
- `PREMIUM_MONTHLY_AI_REQUESTS` (default 10000)

Optional Stripe pay-as-you-go audio credits:
- `STRIPE_SECRET_KEY`
- `STRIPE_WEBHOOK_SECRET`
- `STRIPE_AUDIO_CREDIT_PRICE_ID`
- `STRIPE_AUDIO_CREDIT_SECONDS` (default 3600)

Stripe checkout stays disabled unless all three Stripe credentials/price settings are present. HELPU grants credits only after a signed, verified, paid Checkout webhook. No secrets are committed to the repository.

## Security and privacy

- Audio and screen capture require explicit user action and visible controls.
- No stealth capture, hidden-process behavior, or task-manager evasion is implemented.
- Team documents and sessions require active membership and per-resource access checks.
- Viewer membership overrides editor access on shared sessions.
- Team session events are persisted for resynchronization; WebSocket push is currently process-local.
- Payment webhooks validate Stripe signatures and reject stale timestamps; event IDs and ledger idempotency keys prevent duplicate credit grants.
- Usage limits are enforced server-side, not by client-side counters.

## NOVA five-phase delivery programme

The five phases are: (1) repository and public-feature audit; (2) implementation of missing product capabilities; (3) web and desktop feature parity; (4) provider, collaboration and commercial integrations; and (5) automated, live-provider, security and platform verification. Existing Phase 1–10 work is reused rather than duplicated. See [NOVA feature-parity programme](product/NOVA_FEATURE_PARITY_PROGRAMME.md) and [Phase 10 implementation and release gates](PHASE10_HUDDLEMATE_PARITY.md).

The current branch is not production-release complete. Latest CI exposed one failing backend test caused by the quota test sharing the suite-wide authentication rate-limit bucket; this is being corrected. Provider credentials, real-device acceptance, email delivery and multi-instance WebSocket push remain explicit release gates.
