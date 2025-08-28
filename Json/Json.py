import json
import os

# JSON 文件路徑
file_path = '/Users/unity/Downloads/Json/petboo.json'

# 台灣縣市的排序順序
taiwan_cities_order = [
    "台北市", "新北市", "桃園市", "新竹縣", "新竹市", "苗栗縣", "台中市", "台南市", "高雄市",
    "基隆市", "宜蘭縣", "彰化縣", "南投縣",
    "雲林縣", "嘉義縣", "嘉義市", "屏東縣", "台東縣", "花蓮縣", "澎湖縣", "金門縣", "連江縣"
]

# 根據縣市名稱來獲取排序的優先級
def get_city_priority(address):
    # 遍歷台灣縣市的排序順序，根據縣市名稱匹配
    for index, city in enumerate(taiwan_cities_order):
        if address.startswith(city):
            return index
    # 如果找不到縣市，返回一個較大的值，讓它排在最後
    return len(taiwan_cities_order)

# 檢查文件是否存在
if not os.path.exists(file_path):
    print(f"File not found: {file_path}")
else:
    # 初始化 id
    id = 1

    # 使用 UTF-8 編碼讀取 JSON 文件
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

# 確保 "pet_restaurant" 是一個列表
    if "pet_restaurant" in data and isinstance(data["pet_restaurant"], list):
        # 根據 address 欄位進行排序
        data["pet_restaurant"] = sorted(
            data["pet_restaurant"], 
            key=lambda x: (get_city_priority(x["address"]), x["address"])
        )

        # 遍歷 "pet_restaurant" 列表中的每個字典元素
        for element in data["pet_restaurant"]:
            if isinstance(element, dict):
                element['id'] = id  # 更新當前元素的 id
                id += 1
            else:
                print(f"Skipping element that is not a dictionary: {element}")
    else:
        print(f"'pet_restaurant' not found or is not a list.")

    # 使用 UTF-8 編碼寫回文件，並設置 ensure_ascii=False 防止中文被轉成 Unicode
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Updated JSON data with incremented IDs from 1 to {id - 1}.")