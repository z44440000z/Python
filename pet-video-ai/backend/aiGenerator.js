// 這裡用 node-canvas + ffmpeg 製作簡單動畫示範
const fs = require('fs');
const path = require('path');
const { exec } = require('child_process');
const { createCanvas, loadImage } = require('canvas');

async function generateVideoFromAI(photoPath, description) {
    const framesDir = path.join(__dirname, 'frames');
    if (!fs.existsSync(framesDir)) fs.mkdirSync(framesDir);

    // 生成 16 張簡單動畫幀
    const frames = [];
    const img = await loadImage(photoPath);
    for (let i = 0; i < 16; i++) {
        const canvas = createCanvas(img.width, img.height);
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = 'white';
        ctx.fillRect(0, 0, img.width, img.height);
        ctx.drawImage(img, 0, 0);

        // 在圖片上加一些文字 + 簡單移動效果
        ctx.fillStyle = 'red';
        ctx.font = '40px Arial';
        ctx.fillText(description, 20, 50 + i*2);

        const framePath = path.join(framesDir, `frame_${i}.png`);
        fs.writeFileSync(framePath, canvas.toBuffer('image/png'));
        frames.push(framePath);
    }

    // 使用 ffmpeg 合成影片
    const videoPath = path.join(__dirname, 'output.mp4');
    await new Promise((resolve, reject) => {
        exec(`ffmpeg -y -framerate 4 -i ${framesDir}/frame_%d.png -c:v libx264 -pix_fmt yuv420p ${videoPath}`, (err) => {
            if (err) reject(err);
            else resolve();
        });
    });

    return videoPath;
}

module.exports = { generateVideoFromAI };
