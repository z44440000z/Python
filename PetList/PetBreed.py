import json
from cjklib.characterlookup import CharacterLookup

# 初始化查筆劃用工具
lookup = CharacterLookup('C')

# 載入資料：從 txt 或 json（自動判斷副檔名）
def load_data(file_path):
    if file_path.endswith(".txt"):
        with open(file_path, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip()]
    elif file_path.endswith(".json"):
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    else:
        raise ValueError("只支援 .txt 或 .json 檔案")

# 根據第一個字取得筆劃數
def get_stroke_count(word):
    if not word:
        return float('inf')  # 空字串放後面
    first_char = word[0]
    try:
        return lookup.getStrokeCount(first_char)
    except:
        return float('inf')  # 查不到也放後面

# 主程式
def sort_by_first_char_strokes(file_path):
    data = load_data(file_path)
    sorted_data = sorted(data, key=get_stroke_count)
    
    print("【筆劃數排序後】")
    for item in sorted_data:
        strokes = get_stroke_count(item)
        print(f"{item}（{item[0]}：{strokes} 畫）")

# === 修改成你自己的檔名 ===
sort_by_first_char_strokes("cat.txt")   # 或 "data.json"
