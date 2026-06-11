import tkinter as tk
from PIL import Image, ImageTk


def preview_spritesheet(img_path, cols, rows, num_frames, fps=12):
    """讀取 Sprite Sheet 大圖並彈出視窗播放預覽

    :param img_path: 剛生成的 PNG 大圖路徑
    :param cols: 大圖的欄數 (Columns)
    :param rows: 大圖的行數 (Rows)
    :param num_frames: 總共要播放的影格數 (例如 43)
    :param fps: 每秒播放幾影格 (Frames Per Second)
    """
    # 1. 建立 Tkinter 主視窗
    root = tk.Tk()
    root.title("Sprite Sheet 動態預覽")

    # 設定背景為棋盤格色（灰色），方便看清去底的透明 PNG
    root.configure(bg="#2b2b2b")

    # 2. 讀取大圖並計算單幀尺寸
    try:
        spritesheet = Image.open(img_path)
    except FileNotFoundError:
        print(f"錯誤：找不到圖片檔案 {img_path}")
        return

    sheet_w, sheet_h = spritesheet.size
    frame_w = sheet_w // cols
    frame_h = sheet_h // rows

    print(f"【開始預覽】")
    # 稍微調整視窗大小以符合圖片
    root.geometry(f"{frame_w + 40}x{frame_h + 80}")

    # 3. 在記憶體中進行虛擬切割，並轉為 Tkinter 可用的圖片格式
    frames = []
    for i in range(num_frames):
        r = i // cols
        c = i % cols
        x1 = c * frame_w
        y1 = r * frame_h
        x2 = x1 + frame_w
        y2 = y1 + frame_h

        # 裁剪單影格並快取起來
        frame_img = spritesheet.crop((x1, y1, x2, y2))
        frames.append(ImageTk.PhotoImage(frame_img))

    # 4. 建立 UI 介面元件
    # 顯示動畫的標籤
    label = tk.Label(root, bg="#3c3c3c", bd=2, relief="solid")
    label.pack(padx=20, pady=10)

    # 顯示當前資訊的文字
    info_text = tk.StringVar()
    info_label = tk.Label(
        root, textvariable=info_text, fg="white", bg="#2b2b2b", font=("Arial", 10)
    )
    info_label.pack(pady=5)

    # 5. 核心播放邏輯
    current_idx = [0]  # 使用 list 讓內嵌函式可以修改變數

    def update_frame():
        idx = current_idx[0]

        # 更新圖片與文字狀態
        label.config(image=frames[idx])
        info_text.set(f"影格: {idx + 1} / {num_frames}  |  FPS: {fps}")

        # 計算下一幀 index
        current_idx[0] = (idx + 1) % num_frames

        # 計算延遲毫秒數 (1秒 = 1000毫秒)
        delay_ms = int(1000 / fps)

        # 註冊下一次更新的時間
        root.after(delay_ms, update_frame)

    # 開始執行循環播放
    update_frame()
    root.mainloop()


# ==================== 執行預覽 ====================
# 請根據你剛才轉檔輸出的結果，填入對應的參數：
preview_spritesheet(
    img_path="spritesheet_0_42.png",  # 你的大圖路徑
    cols=7,  # 剛才控制台列印出來的欄數 (Columns)
    rows=7,  # 剛才控制台列印出來的行數 (Rows)
    num_frames=41,  # 實際擷取的總影格數 (0-42 幀共 43 張)
    fps=12,  # 播放速度（可以自由調整測試最流暢的體感）
)