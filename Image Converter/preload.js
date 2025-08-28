const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("electronAPI", {
  selectFolder: (type) => ipcRenderer.invoke("select-folder", type),
  getImageMetaFromBuffer: (buffer, name) =>
    ipcRenderer.invoke("get-image-meta-buffer", buffer, name),
  convertImagesBuffer: (options) =>
    ipcRenderer.invoke("convert-images-buffer", options),
});
