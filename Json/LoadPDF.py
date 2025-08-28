import os
import pdfplumber
import pandas as pd

pdf_path = "miaoli.pdf"

with pdfplumber.open(pdf_path) as pdf:
    table_data = []
    
    # 遍歷所有頁面
    for page in pdf.pages:
        # 提取表格
        tables = page.extract_tables()
        
        # 如果找到了表格
        for table in tables:
            df = pd.DataFrame(table[2:], columns=table[1])  # 使用第2行作為標題
            table_data.append(df)

# 合併所有表格數據
combined_data = pd.concat(table_data)

# 將數據轉換為 JSON 格式
json_data = combined_data.to_json(orient='records', force_ascii=False)

# 將 JSON 儲存到文件
with open("miaoli.json", "w", encoding="utf-8") as f:
    f.write(json_data)

