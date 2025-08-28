import os
import shutil

def move_out_and_delete(folder_path):
    parent_dir = os.path.dirname(folder_path)
    
    for item in os.listdir(folder_path):
        src_path = os.path.join(folder_path, item)
        dst_path = os.path.join(parent_dir, item)

        if item.endswith('.meta'):
            os.remove(src_path)
            print(f"已刪除 .meta 檔案: {src_path}")
            continue

        if os.path.exists(dst_path):
            print(f"警告: {dst_path} 已存在，跳過 {src_path}")
            continue

        shutil.move(src_path, dst_path)
        print(f"已移動: {src_path} -> {dst_path}")

    os.rmdir(folder_path)
    print(f"已刪除資料夾: {folder_path}")

    folder_meta = folder_path + ".meta"
    if os.path.exists(folder_meta):
        os.remove(folder_meta)
        print(f"已刪除資料夾的 .meta 檔案: {folder_meta}")

def process_all_target_folders(root_dir, target_folder_name):
    for current_dir, dirs, files in os.walk(root_dir):
        for d in dirs:
            if d == target_folder_name:
                target_path = os.path.join(current_dir, d)
                print(f"處理資料夾: {target_path}")
                move_out_and_delete(target_path)

# 使用範例
root_directory = r"C:\Users\samoi\Documents\Unity\PetAR\Assets\RedDeer\Dogs"  # 根目錄
target_folder_name = "Dog"    # 要處理的資料夾名稱（比如 "TargetFolder"）
process_all_target_folders(root_directory, target_folder_name)