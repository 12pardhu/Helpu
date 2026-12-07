# HELPU Windows Desktop

A secure Electron + React desktop client for the HELPU API.

## Implemented in this milestone
- Electron main/preload split with context isolation, sandbox, and Node integration disabled in the renderer.
- OS-backed encrypted token storage through Electron safeStorage (requires OS support).
- Sign in and registration against HELPU API.
- Interview, meeting, coding and general copilot modes.
- User-triggered microphone recording and transcription API integration.
- User-triggered screen/window sharing for system-audio capture where the OS/Chromium capture picker supports it.
- User-triggered screenshot analysis; selected screenshots are sent for analysis and not persisted by this client.
- Floating always-on-top assistant window and Ctrl+Shift+H shortcut.

## Run on Windows

    cd apps/desktop
    npm install
    npm run dev

## Build installer

    npm run desktop:build

The installer is produced under release/. Configure the API server in the sign-in screen. The default points at the current HELPU beta.

## Capture and privacy
Audio capture starts only after the user clicks Microphone or Shared system audio and grants operating-system/browser permission. System audio depends on the selected source and OS support; the app reports when no audio track is provided. Screenshots are captured only after the user clicks Analyze screen and chooses a screen/window. No capture runs in the background. Audio and screenshot bytes are not saved by the desktop app; audio is sent to the configured transcription provider and screenshots to the configured vision provider.

## Current limitations
- This is the desktop application foundation; signed installer, auto-update, macOS support, and automated end-to-end desktop tests are not yet completed.
- Live incremental transcription is not implemented; audio is transcribed after the user stops recording.
- Floating assistant runs as a second app window; it does not yet inject or overlay content into third-party apps.
