import zipfile
import json
import xml.etree.ElementTree as ET

# 定義文件路徑
kml_file_path = 'Data/2024寵物友善空間地圖整理-餐廳、旅館.kml'
json_file_path = 'Data/寵物友善空間地圖.json'

# 定義命名空間
namespace = {'kml': 'http://www.opengis.net/kml/2.2'}

# 讀取並解析 .kml 文件
tree = ET.parse(kml_file_path)
root = tree.getroot()

# 遍歷 <Folder> 並提取 <Placemark> 中的數據
folders_data = []
for folder in root.findall('.//kml:Folder', namespace):
    folder_name = folder.find('kml:name', namespace).text if folder.find('kml:name', namespace) is not None else "未命名文件夾"
    placemarks = []

    for placemark in folder.findall('kml:Placemark', namespace):
        name = placemark.find('kml:name', namespace).text if placemark.find('kml:name', namespace) is not None else "未命名地標"
        
        # 如果 name 包含 '*' 則 pet_restaurant/pet_nightEmergency 設置為 True，否則為 False
        if "寵物友善餐廳"in folder_name:
            pet_restaurant = '*' in name
        elif "動物醫院" in folder_name:
            pet_nightEmergency = '*' in name
        
        name = name.replace('*', '')  # 去除 '*' 號
        
        description = placemark.find('kml:description', namespace)
        # 替換 <br> 為逗號
        if description is not None:
            description_text = description.text.replace("<br>", ",")
        else:
            description_text = "無描述"
        
        coordinates = placemark.find('.//kml:coordinates', namespace).text
        lon, lat, alt = map(float, coordinates.split(','))

        if "寵物友善餐廳"in folder_name:
            placemarks.append({
                'name': name,
                'description': description_text,
                'pet_restaurant': pet_restaurant,
            })
        elif "動物醫院" in folder_name:
            placemarks.append({
                'name': name,
                'description': description_text,
                'pet_nightEmergency': pet_restaurant,
            })
        else:
            placemarks.append({
                'name': name,
                'description': description_text,
            })

    folders_data.append({
        folder_name : placemarks
    })

# 檢查是否有數據被提取
if not folders_data:
    print("未提取到任何 folder 數據，請檢查 KML 文件內容。")
else:
    # 將資料轉換為 JSON 格式並保存
    with open(json_file_path, 'w', encoding='utf-8') as json_file:
        json.dump(folders_data, json_file, ensure_ascii=False, indent=2)
        print(f"已成功將 .kml 文件轉換為 {json_file_path}")
