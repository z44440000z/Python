from PIL import Image
import os

# 讀取 WebP 檔案
webp_path = "ecg_seamless_2.webp"  # 替換為你的 WebP 路徑
output_folder = "output_frames"

# 確保輸出資料夾存在
os.makedirs(output_folder, exist_ok=True)

# 開啟 WebP 動畫
with Image.open(webp_path) as img:
    frame = 0
    while True:
        frame_path = os.path.join(output_folder, f"frame_{frame:03d}.png")
        img.save(frame_path, "PNG")  # 儲存成 PNG
        print(f"儲存: {frame_path}")
        
        frame += 1
        try:
            img.seek(frame)  # 移動到下一幀
        except EOFError:
            break  # 沒有更多幀了，結束迴圈
        