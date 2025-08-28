const fs = require("fs");
const path = require("path");
const sharp = require("sharp");

async function convertImages({ inputFiles, outputDir, format, quality }) {
  let converted = 0;

  for (const file of files) {
    const ext = path.extname(file).toLowerCase();
    const valid = [
      ".jpg",
      ".jpeg",
      ".png",
      ".webp",
      ".bmp",
      ".tif",
      ".gif",
      ".heif",
      ".avif",
    ];

    if (!valid.includes(ext)) continue;

    for (const file of inputFiles) {
      try {
        const baseName = path.parse(file).name;
        let outPath = path.join(outputDir, `${baseName}.${format}`);
        let count = 1;

        while (fs.existsSync(outPath)) {
          outPath = path.join(outputDir, `${baseName}_${count}.${format}`);
          count++;
        }

        const inputPath = path.join(inputDir, file);
        const image = sharp(inputPath);

        let options = {};
        if (["jpg", "jpeg", "webp", "avif", "heif"].includes(format)) {
          options.quality = quality;
        }

        await image.toFormat(format, options).toFile(outPath);
        converted++;
      } catch (e) {
        console.error(`錯誤處理 ${file}：`, e);
      }
    }
  }

  return { converted };
}

module.exports = { convertImages };
