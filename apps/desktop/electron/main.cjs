const { app, BrowserWindow, ipcMain, globalShortcut, safeStorage, session, protocol } = require("electron");
protocol.registerSchemesAsPrivileged([{ scheme: "helpu", privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true } }]);
const fs = require("node:fs");
const path = require("node:path");
let mainWindow = null;
let floatingWindow = null;
const tokenFile = () => path.join(app.getPath("userData"), "helpu-session.bin");
function loadToken() {
  try { if (!safeStorage.isEncryptionAvailable()) return null; return safeStorage.decryptString(fs.readFileSync(tokenFile())); }
  catch { return null; }
}
function saveToken(token) {
  if (typeof token !== "string" || token.length > 8192) throw new Error("Invalid session token");
  if (!safeStorage.isEncryptionAvailable()) throw new Error("OS-backed secure storage is unavailable");
  fs.mkdirSync(app.getPath("userData"), { recursive: true });
  fs.writeFileSync(tokenFile(), safeStorage.encryptString(token), { mode: 0o600 });
  return true;
}
function clearToken() { try { fs.rmSync(tokenFile(), { force: true }); } catch {} return true; }
function options(floating) {
  return { width: floating ? 430 : 1120, height: floating ? 640 : 800, minWidth: floating ? 360 : 780, minHeight: floating ? 480 : 620, show: false, frame: !floating, resizable: true, alwaysOnTop: floating, backgroundColor: "#080d18", title: floating ? "HELPU Quick Copilot" : "HELPU", webPreferences: { preload: path.join(__dirname, "preload.cjs"), contextIsolation: true, nodeIntegration: false, sandbox: true, webSecurity: true } };
}
function loadAppWindow(win, floating) {
  if (process.env.VITE_DEV_SERVER_URL) win.loadURL(process.env.VITE_DEV_SERVER_URL + (floating ? "?floating=1" : ""));
  else win.loadURL("helpu://app/index.html" + (floating ? "?floating=1" : ""));
  win.once("ready-to-show", () => win.show());
  win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  win.webContents.on("will-navigate", (event, url) => { const allowed = process.env.VITE_DEV_SERVER_URL || "helpu://app/"; if (!url.startsWith(allowed)) event.preventDefault(); });
}
function toggleFloating() {
  if (floatingWindow && !floatingWindow.isDestroyed()) { if (floatingWindow.isVisible()) floatingWindow.hide(); else floatingWindow.show(); return; }
  floatingWindow = new BrowserWindow(options(true)); loadAppWindow(floatingWindow, true); floatingWindow.on("closed", () => { floatingWindow = null; });
}
function createMainWindow() { mainWindow = new BrowserWindow(options(false)); loadAppWindow(mainWindow, false); mainWindow.on("closed", () => { mainWindow = null; }); }
app.whenReady().then(async () => {
  const appRoot = path.resolve(__dirname, "../dist");
  await protocol.handle("helpu", (request) => {
    const url = new URL(request.url);
    const relative = decodeURIComponent(url.pathname).split("/").filter(Boolean).join("/") || "index.html";
    const target = path.resolve(appRoot, relative);
    if (target !== appRoot && !target.startsWith(appRoot + path.sep)) return new Response("Not found", { status: 404 });
    const ext = path.extname(target).toLowerCase();
    const types = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".woff2": "font/woff2", ".ico": "image/x-icon" };
    return new Response(fs.readFileSync(target), { headers: { "content-type": types[ext] || "application/octet-stream" } });
  });
  session.defaultSession.setPermissionRequestHandler((_webContents, permission, callback) => callback(permission === "media" || permission === "display-capture"));
  ipcMain.handle("helpu:get-token", () => loadToken());
  ipcMain.handle("helpu:save-token", (_event, token) => saveToken(token));
  ipcMain.handle("helpu:clear-token", () => clearToken());
  ipcMain.handle("helpu:toggle-floating", () => { toggleFloating(); return true; });
  createMainWindow(); globalShortcut.register("CommandOrControl+Shift+H", toggleFloating);
  app.on("activate", () => { if (BrowserWindow.getAllWindows().length === 0) createMainWindow(); });
});
app.on("will-quit", () => globalShortcut.unregisterAll());
app.on("window-all-closed", () => { if (process.platform !== "darwin") app.quit(); });
