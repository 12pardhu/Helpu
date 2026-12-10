# HELPU Phase 7 — Reliability & Security

## API rate limiting
- Replaces the unbounded per-IP deque map with a lock-protected bounded store.
- Configurable per-minute limits: `RATE_LIMIT_AUTH_PER_MINUTE` (60), `RATE_LIMIT_AI_PER_MINUTE` (45), and `RATE_LIMIT_GENERAL_PER_MINUTE` (240).
- Invalid or out-of-range values are safely normalized.
- 429 responses include `Retry-After`, `X-RateLimit-Limit`, and `X-RateLimit-Remaining`; successful API responses include limit and remaining headers.
- OPTIONS preflight and health/status probes are not charged.
- The store periodically prunes expired keys and caps memory use.

## Deployment note
The limiter is process-local and protects each application worker independently. It is not a distributed quota system. Before scaling to multiple Render instances/workers, configure a shared Redis/Valkey-backed limiter. Do not treat the current in-memory limit as a billing or plan-enforcement guarantee.

## Security and regression coverage
- Deterministic sliding-window boundary and recovery tests.
- Environment configuration validation tests.
- HTTP integration test for 429 and retry headers.
- Regression test for security headers.
- Existing account ownership, token rotation, deletion, password reset, transcript privacy, and retention tests remain part of the full suite.

## Operations
Tune limits through Render environment variables. Start with defaults; lower limits may affect legitimate interview transcription and AI requests. Monitor 429 frequency before changing them.
