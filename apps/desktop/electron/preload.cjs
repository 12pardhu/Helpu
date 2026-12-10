const { contextBridge, ipcRenderer } = require("electron");
contextBridge.exposeInMainWorld("helpuDesktop", {
  getToken: () => ipcRenderer.invoke("helpu:get-token"),
  saveToken: (token) => ipcRenderer.invoke("helpu:save-token", token),
  clearToken: () => ipcRenderer.invoke("helpu:clear-token"),
  toggleFloating: () => ipcRenderer.invoke("helpu:toggle-floating"),
  getActiveSession: () => ipcRenderer.invoke("helpu:session:get"),
  setActiveSession: (session) => ipcRenderer.invoke("helpu:session:set", session),
  onActiveSession: (callback) => {
    const listener = (_event, value) => callback(value);
    ipcRenderer.on("helpu:session:changed", listener);
    return () => ipcRenderer.removeListener("helpu:session:changed", listener);
  },
  getOverlayOptions: () => ipcRenderer.invoke("helpu:overlay:get"),
  setOverlayOptions: (options) => ipcRenderer.invoke("helpu:overlay:set", options),
  onOverlayOptions: (callback) => {
    const listener = (_event, value) => callback(value);
    ipcRenderer.on("helpu:overlay:changed", listener);
    return () => ipcRenderer.removeListener("helpu:overlay:changed", listener);
  },
  focusMainWindow: () => ipcRenderer.invoke("helpu:window:focus-main"),
  hideFloatingWindow: () => ipcRenderer.invoke("helpu:window:hide-floating"),
  clearSharedToken: () => ipcRenderer.invoke("helpu:auth:clear"),
  onAuthCleared: (callback) => {
    const listener = () => callback();
    ipcRenderer.on("helpu:auth:cleared", listener);
    return () => ipcRenderer.removeListener("helpu:auth:cleared", listener);
  },
  platform: process.platform,
});
