const { app, BrowserWindow, ipcMain, dialog } = require("electron");
const fs = require("fs");
const os = require("os");
const sharp = require("sharp");
const path = require("path");
const { convertImages } = require("./image-utils");
const Tiff = require("tiff.js");

function createWindow() {
  const win = new BrowserWindow({
    width: 800,
    height: 600,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      webSecurity: false,
    },
  });

  win.loadFile("renderer/index.html");
}

app.whenReady().then(createWindow);

ipcMain.handle("select-folder", async (_, type) => {
  const result = await dialog.showOpenDialog({ properties: ["openDirectory"] });
  return result.canceled ? null : result.filePaths[0];
});

ipcMain.handle("get-image-meta-buffer", async (_, buffer, filename) => {
  const tempPath = path.join(os.tmpdir(), `${Date.now()}-${filename}`);
  fs.writeFileSync(tempPath, Buffer.from(buffer));

  const image = sharp(tempPath);
  const metadata = await image.metadata();

  // 如果是 TIFF，轉換並返回 PNG 的 buffer
  if (metadata.format === "tiff") {
    const pngBuffer = await image.png().toBuffer();
    fs.unlinkSync(tempPath); // 刪除原始 TIFF 臨時檔案
    return {
      width: metadata.width,
      height: metadata.height,
      format: "PNG",
      previewBuffer: pngBuffer, // 新增預覽用 buffer
    };
  }

  fs.unlink(tempPath, () => {});
  return metadata;
});

// 處理圖片轉換
ipcMain.handle("convert-images-buffer", async (_, options) => {
  const { images, outputDir, format, quality } = options;
  const results = [];

  let converted = 0;

  for (const image of images) {
    try {
      const buffer = Buffer.from(image.buffer);
      const outputName = path.parse(image.name).name + "." + format;
      const outputPath = path.join(outputDir, outputName);

      let pipeline = sharp(buffer);
      if (["jpg", "jpeg"].includes(format)) {
        pipeline = pipeline.jpeg({ quality });
      } else if (format === "png") {
        pipeline = pipeline.png();
      } else if (format === "webp") {
        pipeline = pipeline.webp({ quality });
      } else if (format === "avif") {
        pipeline = pipeline.avif({ quality });
      } else if (["tif", "tiff"].includes(format)) {
        pipeline = pipeline.tiff();
      } else if (format === "heif") {
        pipeline = pipeline.heif({ quality });
      } else if (format === "gif") {
        pipeline = pipeline.gif();
      } else if (format === "bmp") {
        pipeline = pipeline.bmp();
      }

      await pipeline.toFile(outputPath);
      results.push({ success: true, name: image.name });
      converted++;
    } catch (e) {
      console.error("轉換錯誤：", e);
      results.push({ success: false, name: image.name, error: e.message });
    }
  }

  return { converted };
});
