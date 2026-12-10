# Interview Copilot Answer Experience

## Response behavior
- Interview-ready answers are a single, speakable response of roughly 70–110 words.
- Concise answers are roughly 35–60 words in 2–4 short sentences.
- STAR answers use Situation, Task, Action, Result and remain roughly 90–130 words.
- Technical answers lead with the direct response and one relevant implementation detail or trade-off.
- The assistant answers the current question only. It does not pre-answer hypothetical follow-ups.
- Candidate-specific claims must be supported by the selected resume or conversation. Missing evidence must be called out, never invented.

## Streaming and latency
- The streaming endpoint supports Gemini's `streamGenerateContent` SSE API as well as OpenAI-compatible chat completions.
- Stream partial text as soon as the provider emits it.
- Keep streamed generation bounded and trim excess context while preserving the separate non-streaming endpoint behavior.

## Acceptance checks
1. With Gemini configured, the streaming endpoint returns incremental answer deltas.
2. Selecting Interview-ready yields one natural, spoken answer.
3. Selecting STAR yields a compact STAR answer without fabricated resume details.
4. Follow-up questions use recent session context without adding unrelated answers.
5. The Copilot interface presents the question composer and answer as the primary workflow.
