const { contextBridge, ipcRenderer } = require("electron");
contextBridge.exposeInMainWorld("helpuDesktop", {
  getToken: () => ipcRenderer.invoke("helpu:get-token"),
  saveToken: (token) => ipcRenderer.invoke("helpu:save-token", token),
  clearToken: () => ipcRenderer.invoke("helpu:clear-token"),
  toggleFloating: () => ipcRenderer.invoke("helpu:toggle-floating"),
  platform: process.platform,
});
