# HELPU Phase 3 — Custom AI Assistants

## Delivered in this milestone
- Each signed-in account can save up to 10 reusable assistant profiles.
- A profile contains a name (1–60 characters), optional description (up to 180 characters), and instructions (1–2,000 characters).
- Profiles are stored in the account's existing preferences record; no schema migration is required.
- The Copilot workspace provides a selector for the default HELPU behavior or one saved profile.
- The selected profile is applied to streamed answers, fallback non-streaming answers, and detected-question auto answers.
- Profile reads and writes are scoped to the authenticated account.
- Updating ordinary preferences preserves existing profiles.

## Safety
Custom instructions are additional user preferences. They do not override HELPU's system-level accuracy, privacy, or evidence requirements. Users should not put passwords, API keys, or other secrets in profile instructions.

## Manual acceptance
1. Sign in and open Settings.
2. Create a profile named `Java Interview Coach`.
3. Add instructions such as: `Use concise spoken answers, include a practical Java example, and ask for missing project context instead of inventing it.`
4. Save assistants and preferences.
5. Open Copilot and select `Java Interview Coach`.
6. Ask a Java interview question and confirm the answer follows the profile.
7. Refresh the page and confirm the profile remains available.
8. Create a second account and confirm the first account's profile is not visible.
9. Remove the profile and save; confirm it disappears from the Copilot selector.

## Not included
- Public assistant marketplace or sharing profiles between accounts.
- Tool execution or external actions triggered by custom instructions.
- Per-assistant model/API key configuration.


## Build note
The backend prompt assembly keeps the custom assistant guidance on a separate Python statement; CI validates syntax before running the API tests.
