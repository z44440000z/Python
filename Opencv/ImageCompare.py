import cv2
import numpy as np
import os
import csv

# 設定路徑
template_folder = "templates"   # 圖示資料夾路徑
input_folder = "input"          # 輸入資料夾路徑
output_folder = "output"        # 輸出資料夾路徑

csv_output_path = "result_log.csv"      # CSV 檔案路徑
reference_path = "reference/ref.jpg"    # 參考圖片路徑
gear_icon_path = os.path.join(template_folder, "gear_icon.png") # 齒輪圖示
back_icon_path = os.path.join(template_folder, "back_icon.png") # 返回圖示

# 建立輸出資料夾
os.makedirs(output_folder, exist_ok=True)

# 參數
threshold = 0.8             # 模板比對的相似度的門檻值（0-1），高於此值才算位置正確
position_tolerance = 10     # 位置容忍度（像素）

def find_template_position(image, template):
    # 將原始圖（image）和模板圖（template）轉換為灰階，因為模板比對不需要顏色資訊
    img_gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    tpl_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
    
    # 使用模板比對函式，找出模板在原圖中的匹配程度
    # TM_CCOEFF_NORMED 是一種比對方法，輸出為相似度值矩陣（範圍為 -1 到 1）
    result = cv2.matchTemplate(img_gray, tpl_gray, cv2.TM_CCOEFF_NORMED)
    
    # 從比對結果中找出最大相似度的位置
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    
    # 如果相似度高於設定的門檻值（threshold），代表找到匹配位置，回傳該位置與相似度
    if max_val >= threshold:
        return max_loc, max_val # 回傳找到的位置和相似度值
    
    # 否則，位置回傳 None 表示沒有找到，仍回傳相似度值
    return None, max_val


# 載入圖像
reference = cv2.imread(reference_path)
gear_icon = cv2.imread(gear_icon_path)
back_icon = cv2.imread(back_icon_path)

if reference is None or gear_icon is None or back_icon is None:
    raise Exception("無法讀取其中一張圖片，請確認檔案存在")

# Step 1: 在 ref.jpg 中找出 back_icon 的標準位置
standard_pos, conf = find_template_position(reference, gear_icon)
if standard_pos is None:
    raise Exception("❌ 無法在 reference 中找到 gear_icon.png")

print(f"✅ 標準位置為：{standard_pos} (相似度: {conf:.2f})")

# 取得模板大小
h, w = gear_icon.shape[:2]

# 準備 CSV 檔案
with open(csv_output_path, mode='w', newline='', encoding='utf-8-sig') as file:
    writer = csv.writer(file)
    writer.writerow(["編號", "圖片", "是否有icon", "成功對位", "實際位置", "期望位置", "dx(水平偏移)", "dy(垂直偏移)", "相似度", "狀態"])

    # Step 2: 比對每張 INPUT 圖片
    for idx, img_name in enumerate(os.listdir(input_folder)):
        if not img_name.lower().endswith(('.jpg', '.jpeg', '.png')):
            continue

        img_path = os.path.join(input_folder, img_name)
        img = cv2.imread(img_path)
        if img is None:
            continue

        found_pos, val = find_template_position(img, back_icon)
        if found_pos is None:
            print(f"[{img_name}] 找不到 back_icon.png（相似度: {val:.2f}）")

            # 設置變數
            found_icon = "❌"
            pos_right = "-"
            actual_pos = "-"
            expected_pos = "-"
            dx = "-"
            dy = "-"
            confidence = f"{val:.2f}"
            status = "找不到Icon"

            writer.writerow([idx + 1, img_name, found_icon, pos_right, actual_pos, expected_pos, dx, dy, confidence, status])
            continue

        dx = abs(found_pos[0] - standard_pos[0])
        dy = abs(found_pos[1] - standard_pos[1])

        if dx > position_tolerance or dy > position_tolerance:
            print(f"[{img_name}] 位置錯誤：應在 {standard_pos}，但出現在 {found_pos} (差距: {dx}, {dy})")
            img_marked = img.copy()

            # 畫出預期位置（紅框）
            cv2.rectangle(img_marked, standard_pos, (standard_pos[0]+w, standard_pos[1]+h), (0,0,255), 2)
            # 畫出實際位置（綠框）
            cv2.rectangle(img_marked, found_pos, (found_pos[0]+w, found_pos[1]+h), (0,255,0), 2)

            save_path = os.path.join(output_folder, f"marked_{img_name}")
            cv2.imwrite(save_path, img_marked)

            # 設置變數
            found_icon = "✅"
            pos_right = "❌"
            actual_pos = found_pos
            expected_pos = standard_pos
            confidence = f"{val:.2f}"
            status = "位置錯誤"

            # writer.writerow([idx + 1, img_name, "✅", "❌", found_pos, standard_pos, dx, dy, f"{val:.2f}", "位置錯誤"])
        else:
            print(f"[{img_name}] 位置正確")
            # 變數
            found_icon = "✅"
            pos_right = "✅"
            actual_pos = found_pos
            expected_pos = standard_pos
            confidence = f"{val:.2f}"
            status = "位置正確"
            # writer.writerow([idx + 1, img_name, "✅", "✅", found_pos, standard_pos, dx, dy, f"{val:.2f}", "位置正確"])

        writer.writerow([idx + 1, img_name, found_icon, pos_right, actual_pos, expected_pos, dx, dy, confidence, status])


