from PIL import Image

# HEX 轉 RGB
def hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

# 定義要處理的顏色組
# 格式: (舊色HEX, 新色HEX, tolerance, mode)
# mode 可為 "swap(↔ 對調)" 或 "replace(→ 替換)"
swap_colors_hex = [
    ("#ff6300", "#ffffff", 100, "replace"),
    ("#212121", "#e16600", 15, "replace"),
    ("#101010", "#cc4902", 200, "replace"),
]

# 轉換成 (RGB1, RGB2, tolerance, mode)
swap_colors = [(hex_to_rgb(a), hex_to_rgb(b), tol, mode) for a, b, tol, mode in swap_colors_hex]

def process_colors_in_image(img, swap_colors):
    img = img.convert("RGBA")
    pixels = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = pixels[x, y]
            for color1, color2, tol, mode in swap_colors:
                if (abs(r - color1[0]) <= tol and
                    abs(g - color1[1]) <= tol and
                    abs(b - color1[2]) <= tol):
                    pixels[x, y] = (*color2, a)  # color1 → color2
                    break
                elif mode == "swap" and (  # 只有 swap 模式才處理反向
                      abs(r - color2[0]) <= tol and
                      abs(g - color2[1]) <= tol and
                      abs(b - color2[2]) <= tol):
                    pixels[x, y] = (*color1, a)  # color2 → color1
                    break
    return img

# 開啟 GIF
gif = Image.open("loading_gif.gif")
frames = []

while True:
    new_frame = process_colors_in_image(gif.copy(), swap_colors)
    frames.append(new_frame)
    try:
        gif.seek(gif.tell() + 1)
    except EOFError:
        break

# 輸出 GIF
frames[0].save(
    "output.gif",
    save_all=True,
    append_images=frames[1:],
    loop=0,
    duration=gif.info['duration'],
    dither=Image.NONE,
)