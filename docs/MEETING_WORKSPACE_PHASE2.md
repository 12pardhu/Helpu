# HELPU Phase 2 — Meeting workspace

## Delivered in this milestone
- Account-scoped meeting-minutes export endpoint: \`GET /api/v1/meetings/{session_id}/export\`.
- Markdown export includes the meeting title, creation time, saved transcript/notes and HELPU summary in chronological order.
- Export is limited to the signed-in account and meeting sessions only.
- Empty sessions return HTTP 409 with a clear message; unknown or another user's sessions return HTTP 404.
- Web workspace shows an **Export minutes** control when a meeting session is active.

## Manual acceptance
1. Sign in and create a Meeting session.
2. Paste at least 20 characters of meeting transcript and choose **Summarize meeting**.
3. After the result is saved, choose **Export minutes**.
4. Confirm a Markdown file downloads with both transcript and HELPU summary.
5. Sign in as another account and verify the first account's meeting export is inaccessible.

## Release notes
- The export uses saved session messages. If transcript saving is disabled or no meeting content has been saved, export returns HTTP 409 rather than silently producing an empty file.
- This does not yet implement audio recording/playback, speaker diarization, real-time meeting summary updates, or shared meeting workspaces.
- Provider credentials are still required to generate AI summaries; this feature exports already-saved meeting content and does not bypass provider configuration.
