import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import os

# 設定輸出路徑
webp_path = os.path.join(os.path.expanduser("~"), "Downloads", "T_Electrocardiogram.webp")

# 初始化圖表
fig, ax = plt.subplots(figsize=(8, 3), dpi=100)
fig.patch.set_alpha(0)  # 透明背景
ax.set_facecolor("none")

# 參數設定
total_time = 3.0  # 總時長 (秒)
fps = 30          # 幀率
total_frames = int(total_time * fps)
x_data = np.linspace(0, total_time, total_frames)

# 預先計算完整波形（確保首尾一致）
def generate_ecg_wave(t):
    t = t % 1.0  # 1秒一個心跳週期
    if t < 0.1: return 10 * np.sin(2 * np.pi * t * 5)       # P 波
    elif t < 0.2: return -50 * np.sin(2 * np.pi * (t - 1.) * 10)  # QRS 波群
    elif t < 0.4: return 20 * np.sin(2 * np.pi * (t - 1) * 2)    # T 波
    else: return 0  # 等電位線

# 生成連續的 y_data（加入噪聲並確保 y_data[0] == y_data[-1]）
y_data = np.zeros(total_frames)
for i in range(total_frames):
    t = i / fps  # 當前時間 (秒)
    y_data[i] = 50 + generate_ecg_wave(t) + np.random.uniform(-5, 5)

# 強制首尾一致（無縫銜接）
y_data[-1] = y_data[0]

# 繪製初始線條
line, = ax.plot(x_data, y_data, color="white", linewidth=2)
ax.set_xlim(0, total_time)
ax.set_ylim(-20, 120)
ax.set_xticks([])
ax.set_yticks([])
[ax.spines[side].set_visible(False) for side in ['top', 'right', 'bottom', 'left']]

# 更新函數（無縫循環）
def update(frame):
    frame = frame % total_frames  # 循環幀數
    shifted_data = np.roll(y_data, -frame)  # 滾動數據（取代左移）
    line.set_ydata(shifted_data)
    return line,

# 生成動畫（關閉 blit 避免殘影）
ani = animation.FuncAnimation(
    fig, update, frames=total_frames, interval=1000/fps, blit=False
)

# 保存為動畫 WebP
ani.save(webp_path, writer="pillow", fps=fps, savefig_kwargs={"transparent": True})
print(f"無縫循環動畫已保存至 {webp_path}")