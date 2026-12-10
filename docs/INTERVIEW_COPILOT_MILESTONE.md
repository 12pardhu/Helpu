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

## Live browser capture
- The web client can capture the microphone or user-selected system/tab audio after an explicit browser permission prompt.
- Audio is sent in short chunks to the authenticated transcription WebSocket. The backend reports transcript segments and deterministic question classifications.
- When enabled, detected questions trigger one grounded answer using the current mode/style, selected resume, selected knowledge documents and recent transcript.
- The user can disable auto-answer at any time and stop capture. Capture status remains visible.
- A user-selected screenshot analysis is retained in the current workspace and can be supplied as context to the next answer.
- Speech-to-text still requires a configured transcription provider and real browser/device validation. Capture is not continuous when stopped and HELPU does not record audio to disk through this path.

## Manual acceptance checks (after a verified deployment)
1. Configure a supported transcription provider and confirm Settings reports it configured.
2. Open Copilot and start Live mic; grant browser microphone permission.
3. Speak a direct question and a follow-up. Confirm transcript segments appear and question classification is shown.
4. Keep Auto-answer enabled and confirm one answer is streamed for a detected question.
5. Disable Auto-answer and confirm transcript continues without generating answers.
6. Start Live system audio and choose a browser tab/window that is actively producing audio; confirm transcript updates.
7. Select Screen, share a window, then ask a related question; confirm the answer uses visible screen facts and marks uncertainty.
8. Stop capture and confirm microphone/system-audio indicators stop and no more transcript segments arrive.
9. Repeat with a selected resume and JD/knowledge document; confirm source references and no invented candidate facts.
