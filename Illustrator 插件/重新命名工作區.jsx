var doc = app.activeDocument;
var Name = ""; // 自動取得名稱前綴
var oldsign = "-"; // 舊名稱
var newsign = "_"; // 新名稱

// 取得目前選中的工作區
var selectedIndex = doc.artboards.getActiveArtboardIndex();
var selectedName = doc.artboards[selectedIndex].name;

// 自動擷取 "-" 前的名稱當作 Name
var splitName = selectedName.split(oldsign);
if (splitName.length < 2) {
  alert("選取的工作區名稱沒有包含 '" + oldsign + "'，無法自動取得前綴。");
  exit();
}

var Name = splitName[0];
var matchedArtboards = [];

// 找出所有名稱符合 "Name-" 開頭的工作區
for (var i = 0; i < doc.artboards.length; i++) {
  var abName = doc.artboards[i].name;
  if (abName.indexOf(Name + oldsign) === 0) {
    matchedArtboards.push(i);
  }
}

// 按順序重新命名
for (var j = 0; j < matchedArtboards.length; j++) {
  var idx = matchedArtboards[j];
  doc.artboards[idx].name = Name + newsign + (j + 1);
}

alert(
  "以「" + Name + "」為前綴，重新命名了 " + matchedArtboards.length + " 個工作區！"
);
