# HELPU Phase 8 — Copilot Enhancements

## Scope

Phase 8 improves interview answer continuity and the interview practice workflow across the web and desktop clients.

### Implemented
- Normalize STAR labels such as `STAR`, `STAR method`, and `STAR format` to the same Situation / Task / Action / Result answer guidance.
- Preserve the last eight session messages in streaming Copilot requests, matching the non-streaming context window.
- Detect contextual follow-ups and explicitly instruct the model to answer the new turn in context without repeating the prior answer.
- Add an account-scoped `POST /api/v1/ai/follow-ups` endpoint that returns three next interviewer questions based on the latest saved question and answer.
- Add clickable follow-up suggestions to web and desktop clients; selecting one loads it into the prompt for review before sending.
- Display retrieved document and resume source references in both clients, including non-streaming provider fallback.
- Preserve the current streamed answer after refreshing the session transcript in the web client.

## API

`POST /api/v1/ai/follow-ups`

Requires an authenticated user and an owned interview session with a saved assistant answer. Returns three suggested interviewer questions. The endpoint rejects non-interview mode, missing sessions, sessions without an answer, and sessions owned by another account.

## Verification

Automated coverage is in `tests/test_phase8_copilot.py`:
- STAR style alias consistency.
- Contextual follow-up detection and continuation guidance.
- Three follow-up suggestions and correct use of the latest saved exchange.
- Session account isolation and empty-session rejection.
- Resume source references in non-streaming AI responses.

The phase is not considered complete until CI is green and the pull request is reviewed/merged.
