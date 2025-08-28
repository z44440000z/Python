var doc = app.activeDocument;

if (app.selection.length === 0) {
  alert("請先選取一個或多個物件！");
  exit();
}

// 邊距（單位：點）
var padding = 20;

for (var i = 0; i < app.selection.length; i++) {
  var item = app.selection[i];
  var bounds = item.visibleBounds;

  var left = bounds[0] - padding;
  var top = bounds[1] + padding;
  var right = bounds[2] + padding;
  var bottom = bounds[3] - padding;

  doc.artboards.add([left, top, right, bottom]);
}

// 將最後一個工作區設為選取
doc.artboards.setActiveArtboardIndex(doc.artboards.length - 1);

alert("已為選取的物件建立 " + app.selection.length + " 個工作區！");
