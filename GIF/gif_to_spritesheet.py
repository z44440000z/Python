import math
from PIL import Image


def gif_to_spritesheet(gif_path, output_path, start_frame=0, end_frame=None):
    """將 GIF 的特定幀數範圍轉換為 Sprite Sheet 大圖

    :param gif_path: 輸入的 GIF 檔案路徑
    :param output_path: 輸出的 PNG 檔案路徑
    :param start_frame: 起始幀數（從 0 開始算）
    :param end_frame: 結束幀數（包含該幀）。若為 None 則一路提取到最後一幀
    """
    with Image.open(gif_path) as im:
        frames = []
        current_idx = 0

        try:
            while True:
                # 檢查當前幀是否在我們想要的範圍內
                if current_idx >= start_frame:
                    if end_frame is None or current_idx <= end_frame:
                        # 轉為 RGBA 模式以保留透明通道
                        frames.append(im.copy().convert("RGBA"))
                    else:
                        # 已經超過結束幀，提前結束讀取以節省記憶體
                        break

                current_idx += 1
                im.seek(im.tell() + 1)
        except EOFError:
            pass  # 讀取到 GIF 的最後一幀，正常結束

        num_frames = len(frames)
        if num_frames == 0:
            print(
                f"錯誤：沒有擷取到任何有效的影格！請檢查設定（該 GIF 總幀數可能少於 {start_frame}）"
            )
            return

        # 2. 根據「實際擷取的幀數」重新計算大圖的網格行列數（盡量接近正方形）
        cols = math.ceil(math.sqrt(num_frames))
        rows = math.ceil(num_frames / cols)

        frame_width, frame_height = frames[0].size

        # 3. 建立一張透明底的空白大圖
        spritesheet_width = cols * frame_width
        spritesheet_height = rows * frame_height
        spritesheet = Image.new(
            "RGBA", (spritesheet_width, spritesheet_height), (0, 0, 0, 0)
        )

        # 4. 把擷取出來的每一幀拼接到大圖上
        for i, frame in enumerate(frames):
            r = i // cols
            c = i % cols
            x = c * frame_width
            y = r * frame_height
            spritesheet.paste(frame, (x, y))

        # 5. 儲存結果
        spritesheet.save(output_path)

        actual_end = (
            start_frame + num_frames - 1
            if end_frame is None or end_frame >= (start_frame + num_frames)
            else end_frame
        )
        print(f"【轉換成功】")
        print(f"  - 已擷取範圍：第 {start_frame} 幀 至 第 {actual_end} 幀")
        print(f"  - 總共擷取影格數：{num_frames} 幀")
        print(f"  - Sprite Sheet 版面配置：{cols} 欄 × {rows} 列")
        print(f"  - 儲存路徑：{output_path}")


# ==================== 使用範例 ====================

# 範例一：只提取 0 到 42 幀（共 43 張圖）
gif_to_spritesheet(
    gif_path="my_animation.gif",
    output_path="spritesheet.png",
    start_frame=0,
    end_frame=41,
)

# 範例二：從第 10 幀開始，一直切到最後一幀
# gif_to_spritesheet("my_animation.gif", "spritesheet_10_end.png", start_frame=10, end_frame=None)