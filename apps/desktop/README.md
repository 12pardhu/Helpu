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

## Build installers

Windows:

    npm run desktop:build

macOS (run on macOS):

    npm run desktop:build:mac

Installers are produced under release/. The macOS build produces DMG and ZIP packages for Intel and Apple Silicon. Signing/notarization requires Apple Developer credentials and is not enabled by default. Configure the API server in the sign-in screen. The default points at the current HELPU beta.

## Capture and privacy
Audio capture starts only after the user clicks Microphone or Shared system audio and grants operating-system/browser permission. System audio depends on the selected source and OS support; the app reports when no audio track is provided. Screenshots are captured only after the user clicks Analyze screen and chooses a screen/window. No capture runs in the background. Audio and screenshot bytes are not saved by the desktop app; audio is sent to the configured transcription provider and screenshots to the configured vision provider.

## Current limitations
- macOS packaging is available through `npm run desktop:build:mac` and CI produces unsigned DMG/ZIP artifacts. Apple Developer signing and notarization credentials are required for trusted public distribution; this repository does not claim signed/notarized releases.
- Live incremental transcription is not implemented; audio is transcribed after the user stops recording.
- Floating assistant runs as a second app window; it does not yet inject or overlay content into third-party apps.
