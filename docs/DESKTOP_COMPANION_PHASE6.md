# HELPU Phase 6 — Desktop Companion

## Scope
Phase 6 improves coordination between the Electron main window and the floating Quick Copilot. It does not change the web application or the Render deployment.

## Implemented
- Main and floating windows share one active session identifier and Copilot mode through the Electron main process.
- Session state is broadcast to every open HELPU desktop window and restored when a window opens.
- Signing out clears the OS-backed shared token and notifies all open windows so they leave the authenticated workspace.
- Floating companion quick controls can focus the main window or hide the overlay.
- Users can turn always-on-top behavior on or off and adjust overlay opacity (55–100%).
- The preload bridge exposes narrow, typed IPC methods; renderer Node integration remains disabled and context isolation/sandbox remain enabled.
- Capture remains user-initiated. No background microphone, system-audio, or screen capture was added.

## Manual acceptance checks
1. Sign in from the main desktop window and open the floating assistant with Ctrl+Shift+H.
2. Create a session in either window; verify the other window displays the same session number and mode.
3. Change Copilot mode in either window; verify the shared session mode updates in the other window.
4. Focus the main window from the floating assistant.
5. Hide the floating assistant and reopen it with Ctrl+Shift+H.
6. Turn Always on top off and on; verify the overlay follows the setting.
7. Change opacity across the supported range and verify the overlay appearance changes.
8. Sign out from either window; verify all open windows return to the sign-in screen.
9. Verify microphone, system-audio, and screen capture still require explicit user action.

## Automated validation
The repository CI desktop job runs the TypeScript/Vite production build and Node syntax checks for Electron main/preload files. Windows CI builds the NSIS installer. Manual device/window behavior still requires a Windows desktop smoke test.
