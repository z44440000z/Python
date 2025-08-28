async function selectFolder(type) {
  const path = await window.electronAPI.selectFolder(type);
  if (path) {
    document.getElementById(type + "Dir").value = path;
  }
}

async function startConvert() {
  const format = document.getElementById("format").value;
  const outputDir = document.getElementById("outputDir").value;
  const quality = parseInt(document.getElementById("quality").value);

  if (!outputDir) {
    alert("請先選擇輸出資料夾");
    return;
  }

  const checkboxes = document.querySelectorAll(
    '#preview-list input[type="checkbox"]'
  );
  checkboxes.forEach((cb) => {
    const index = parseInt(cb.dataset.index);
    selectedImages[index].selected = cb.checked;
  });

  const toConvert = selectedImages.filter((img) => img.selected);

  if (toConvert.length === 0) {
    alert("請選擇要轉換的圖片");
    return;
  }

  const status = document.getElementById("status");
  const bar = document.getElementById("bar");
  status.textContent = "轉換中...";
  bar.style.width = "0%";

  const result = await window.electronAPI.convertImagesBuffer({
    images: toConvert.map((img) => ({
      name: img.name,
      buffer: img.buffer, // for IPC serialization
    })),
    outputDir,
    format,
    quality,
  });

  bar.style.width = "100%";
  status.textContent = `轉換完成：${result.converted} 張`;
}

let selectedImages = [];

async function handleDrop(event) {
  event.preventDefault();
  const files = [...event.dataTransfer.files];

  // 釋放之前所有圖片的 Blob URL
  document.querySelectorAll("#preview-list img").forEach((img) => {
    URL.revokeObjectURL(img.src);
  });

  const validFiles = files.filter((f) =>
    /\.(jpg|jpeg|png|webp|bmp|tif|gif|avif|heic|heif)$/i.test(f.name)
  );
  if (validFiles.length === 0) return;

  selectedImages = [];

  for (const file of validFiles) {
    try {
      // 使用FileReader進行更可控的讀取
      const buffer = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = (e) => resolve(e.target.result);
        reader.onerror = (e) => reject(new Error("檔案讀取失敗"));
        reader.readAsArrayBuffer(file);
      });

      const uint8 = new Uint8Array(buffer);
      const meta = await window.electronAPI.getImageMetaFromBuffer(
        uint8.buffer, // 傳遞ArrayBuffer以支援序列化
        file.name
      );

      selectedImages.push({
        name: file.name,
        buffer: uint8.buffer,
        previewBuffer: meta.previewBuffer, // 儲存轉換後的 PNG buffer
        meta,
        selected: true,
      });
    } catch (e) {
      console.error(`處理失敗: ${file.name}`, e);
      // 可加入UI錯誤提示
      alert(`${file.name} 處理失敗: ${e.message}`);
    }
  }

  renderPreviewList();
}

function renderPreviewList() {
  const previewList = document.getElementById("preview-list");

  // 1. 精確釋放預覽圖片的Blob URL
  previewList.querySelectorAll("img").forEach((img) => {
    URL.revokeObjectURL(img.src);
  });

  // 2. 使用文件片段優化DOM操作
  const fragment = document.createDocumentFragment();

  selectedImages.forEach((item, index) => {
    // 3. 安全建立DOM元素
    const preview = document.createElement("div");
    preview.className = "preview-item";

    // 4. 建立複選框並保持選取狀態同步
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.dataset.index = index;
    checkbox.checked = item.selected; // 同步選取狀態

    // 5. 安全建立圖片元素
    const img = document.createElement("img");
    try {
      // 替換原有的 Blob 生成邏輯
      const blob = new Blob([item.previewBuffer || item.buffer]);
      const url = URL.createObjectURL(blob);
      img.src = url;
      img.style.maxWidth = "100px";
      img.style.maxHeight = "100px";
    } catch (e) {
      console.error("建立Blob失敗:", e);
      img.alt = "圖片載入失敗";
    }

    // 6. 建立說明文字
    const desc = document.createElement("span");
    desc.textContent = `${item.name} (${item.meta.width}x${item.meta.height})`;

    // 7. 組裝元素
    preview.append(checkbox, img, document.createElement("br"), desc);
    fragment.appendChild(preview);
  });

  // 8. 批次DOM操作
  // previewList.innerHTML = ""; // 清空列表
  previewList.appendChild(fragment);
}
