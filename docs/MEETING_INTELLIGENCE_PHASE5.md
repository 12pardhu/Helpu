# HELPU Phase 5 — Meeting Intelligence

## Scope

Phase 5 turns a meeting transcript into a reviewable, persistent meeting record with structured decisions and trackable follow-ups. The transcript remains editable and can be re-analyzed when corrections are needed.

## User capabilities

- Analyze a reviewed transcript into an executive summary, key discussion points, decisions, risks, open questions, follow-ups, and action items.
- Preserve transcript wording and distinguish explicit facts from missing information.
- Mark action-item owners as `Unassigned` and dates as `Not specified` when the transcript does not state them.
- Reopen a meeting to review its saved transcript and extracted intelligence.
- Edit the saved transcript and re-run analysis.
- Track each action item as Pending, In progress, or Completed.
- Preserve matching action-item statuses when a meeting is re-analyzed.
- Export structured meeting minutes, reviewed transcript, decisions, follow-ups, and action-item statuses as Markdown.

## API

- `POST /api/v1/meetings/summarize` — analyze a transcript and persist the result when a meeting `session_id` is supplied.
- `GET /api/v1/meetings/{session_id}/intelligence` — retrieve the saved meeting record and action items.
- `PATCH /api/v1/meetings/{session_id}/transcript` — update the reviewed transcript.
- `PATCH /api/v1/meetings/{session_id}/actions/{action_id}` — update action-item status, task, owner, or due date.
- `GET /api/v1/meetings/{session_id}/export` — export the complete meeting record.

## Storage and privacy

- Alembic revision `0006_meeting_intelligence` creates `meeting_insights` and `meeting_action_items`.
- Every read and write checks the authenticated account and meeting session ownership.
- Meeting insights and action items are deleted with their parent session/account.
- Audio capture remains user initiated; this phase stores the reviewed transcript only when meeting analysis is saved.
- Existing meeting export remains backward compatible for sessions that only contain transcript/summary messages.

## Verification

The Phase 5 test suite covers structured extraction, missing owner/date handling, persistence, transcript edits, action status changes, invalid statuses, and cross-account access denial. CI also runs backend compilation, Alembic migrations, tests, web/desktop builds, Docker build, and the Windows installer.
