/**
 * Google Apps Script - Nhan du lieu chuyen xe tu Chrome Extension va ghi vao Sheet.
 *
 * HUONG DAN DEPLOY:
 * 1. Mo Google Sheet ban muon luu du lieu
 * 2. Vao menu Extensions > Apps Script
 * 3. Xoa code cu, dan toan bo code nay vao
 * 4. Bam Save (Ctrl+S)
 * 5. Bam Deploy > New deployment
 *    - Type: Web app
 *    - Execute as: Me
 *    - Who has access: Anyone
 * 6. Bam Deploy, copy URL dan vao extension (truong "Google Sheets Web App URL")
 *
 * CAU TRUC SHEET:
 * Sheet ten "Chuyen xe" se duoc tu dong tao neu chua co.
 * Cot: Ngay | Trip ID | Tuyen | Tu | Den | Gio xuat ben | Tai xe 1 | Tai xe 2 | BKS | Cap nhat luc
 */

var SHEET_NAME = "Chuyen xe";

var HEADERS = [
  "ID",
  "Ngay",
  "Trip ID",
  "Tuyen",
  "Tu",
  "Den",
  "Gio xuat ben",
  "Tai xe",
  "BKS",
  "Cap nhat luc",
  "Ghi chú",
  "Loại lượt",
];

function classifyTripType(note, tai_xe_1, tai_xe_2) {
  var noteStr = String(note || "").trim().toUpperCase();

  // Neu ghi chu co "3L-2X" thi la 3 Lai 2 Xe
  if (noteStr.includes("3L-2X")) {
    return "3 Lái 2 Xe";
  }

  // Neu co ca 2 tai xe thi 2 Lai
  var hasDriver1 = Boolean(String(tai_xe_1 || "").trim());
  var hasDriver2 = Boolean(String(tai_xe_2 || "").trim());
  if (hasDriver1 && hasDriver2) {
    return "2 Lái";
  }

  // Neu chi 1 tai xe thi 1 Lai
  if (hasDriver1 || hasDriver2) {
    return "1 Lái";
  }

  // Neu khong co tai xe thi trong
  return "";
}

function normalizeTripId(value) {
  return String(value == null ? "" : value).trim();
}

function normalizeDriverName(value) {
  return String(value == null ? "" : value).trim();
}

function buildCapNhatLuc(item, fallbackNow) {
  if (item.cap_nhat_luc) return item.cap_nhat_luc;
  if (item.capNhatLuc) return item.capNhatLuc;
  if (item.cap_nhat_luc_str) return item.cap_nhat_luc_str;
  return fallbackNow;
}

function normalizeIncomingItem(item) {
  if (Array.isArray(item)) {
    // Array order from some clients:
    // ID, Ngay, Trip ID, Tuyen, Tu, Den, Gio xuat ben, Tai xe, BKS, Cap nhat luc, Ghi chu, Loai luot
    return {
      id: item[0] || "",
      ngay: item[1] || "",
      trip_id: item[2] || "",
      tuyen: item[3] || "",
      tu: item[4] || "",
      den: item[5] || "",
      gio_xuat_ben: item[6] || "",
      tai_xe_1: item[7] || "",
      tai_xe_2: "",
      bks: item[8] || "",
      cap_nhat_luc: item[9] || "",
      note: item[10] || "",
    };
  }
  return item || {};
}

function buildRowsForItem(item, now) {
  item = normalizeIncomingItem(item);
  var tripId = normalizeTripId(item.trip_id);
  var ngay = item.ngay || "";
  if (!tripId) {
    return [];
  }

  var d1 = normalizeDriverName(item.tai_xe_1);
  var d2 = normalizeDriverName(item.tai_xe_2);
  var capNhatLuc = buildCapNhatLuc(item, now);

  var base = [
    "", // Placeholder for ID, will be set below
    ngay,
    tripId,
    item.tuyen || "",
    item.tu || "",
    item.den || "",
    item.gio_xuat_ben || "",
  ];

  var rows = [];
  // If both drivers exist and are different, create two rows
  if (d1 && d2 && d1 !== d2) {
    rows.push({
      key: ngay + "_" + tripId + "_" + d1,
      row: [ngay + "_" + tripId + "_" + d1].concat(base.slice(1)).concat([
        d1,
        item.bks || "",
        capNhatLuc,
        item.note || "",
        "2 Lái",
      ]),
    });
    rows.push({
      key: ngay + "_" + tripId + "_" + d2,
      row: [ngay + "_" + tripId + "_" + d2].concat(base.slice(1)).concat([
        d2,
        item.bks || "",
        capNhatLuc,
        item.note || "",
        "2 Lái",
      ]),
    });
    return rows;
  }

  // Only one driver or both are the same
  var onlyDriver = d1 || d2 || "";
  var uniqueId = ngay + "_" + tripId + (onlyDriver ? ("_" + onlyDriver) : "");
  rows.push({
    key: uniqueId,
    row: [uniqueId].concat(base.slice(1)).concat([
      onlyDriver,
      item.bks || "",
      capNhatLuc,
      item.note || "",
      classifyTripType(item.note, onlyDriver, ""),
    ]),
  });
  return rows;
}

function doPost(e) {
  try {
    var body = JSON.parse(e.postData.contents);
    var items = body.items;

    if (!items || !Array.isArray(items) || items.length === 0) {
      return jsonResponse({ status: "error", message: "Khong co du lieu items." });
    }

    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = ss.getSheetByName(SHEET_NAME);

    if (!sheet) {
      sheet = ss.insertSheet(SHEET_NAME);
      sheet.appendRow(HEADERS);
      sheet.setFrozenRows(1);
      sheet.getRange(1, 1, 1, HEADERS.length).setFontWeight("bold");
    }

    // Đọc toàn bộ dữ liệu hiện có (bao gồm cả Cap nhat luc)
    var lastRow = sheet.getLastRow();
    var dataRange = sheet.getRange(2, 1, Math.max(lastRow - 1, 0), HEADERS.length);
    var existingRows = dataRange.getValues();
    // Map: trip_id|driver -> {rowIndex, capNhatLuc, idValue, allData}
    var tripIdMap = {};
    for (var i = 0; i < existingRows.length; i++) {
      var row = existingRows[i];
      var tripId = normalizeTripId(row[2]); // cột 3 là Trip ID
      var driver = normalizeDriverName(row[7]); // cột 8 là Tai xe
      var rowKey = tripId + "|" + driver;
      var capNhatLuc = row[9]; // cột 10 là Cap nhat luc
      tripIdMap[rowKey] = { rowIndex: i + 2, capNhatLuc: capNhatLuc, idValue: row[0], allData: row };
    }

    var now = new Date().toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" });
    var newRows = [];
    var updatedRows = 0;
    var skippedRows = 0;

    for (var i = 0; i < items.length; i++) {
      var item = items[i];
      var rowsFromItem = buildRowsForItem(item, now);
      if (rowsFromItem.length === 0) {
        skippedRows++;
        continue;
      }

      for (var j = 0; j < rowsFromItem.length; j++) {
        var rowEntry = rowsFromItem[j];
        var rowKey = rowEntry.key;
        var newRow = rowEntry.row;
        var newCapNhatLuc = newRow[9];

        if (tripIdMap[rowKey]) {
          // Đã có trip_id|driver, kiểm tra Cap nhat luc
          var oldCapNhatLuc = tripIdMap[rowKey].capNhatLuc;
          var isNewer = false;
          try {
            var oldDate = new Date(oldCapNhatLuc);
            var newDate = new Date(newCapNhatLuc);
            if (isNaN(oldDate.getTime())) oldDate = new Date(0);
            if (isNaN(newDate.getTime())) newDate = new Date(0);
            isNewer = newDate > oldDate;
          } catch (e) {
            isNewer = false;
          }

          if (isNewer) {
            // Giu nguyen ID da co khi update.
            newRow[0] = tripIdMap[rowKey].idValue;
            sheet.getRange(tripIdMap[rowKey].rowIndex, 1, 1, HEADERS.length).setValues([newRow]);
            updatedRows++;
          } else {
            skippedRows++;
          }
        } else {
          // Thêm mới
          newRows.push(newRow);
          tripIdMap[rowKey] = { rowIndex: -1, capNhatLuc: newCapNhatLuc, idValue: "", allData: newRow };
        }
      }
    }

    if (newRows.length > 0) {
      var maxId = 0;
      for (var k = 0; k < existingRows.length; k++) {
        var idNum = Number(existingRows[k][0]);
        if (!isNaN(idNum) && idNum > maxId) {
          maxId = idNum;
        }
      }
      for (var n = 0; n < newRows.length; n++) {
        maxId += 1;
        newRows[n][0] = maxId;
      }
      sheet.getRange(sheet.getLastRow() + 1, 1, newRows.length, HEADERS.length).setValues(newRows);
    }

    return jsonResponse({
      status: "ok",
      message: "Da ghi " + newRows.length + " dong moi, cap nhat " + updatedRows + " dong, bo qua " + skippedRows + " dong.",
      rows_written: newRows.length,
      rows_updated: updatedRows,
      rows_skipped: skippedRows,
    });

  } catch (err) {
    return jsonResponse({ status: "error", message: err.toString() });
  }
}

function doGet(e) {
  return jsonResponse({ status: "ok", message: "Apps Script dang chay. Dung POST de gui du lieu." });
}

function jsonResponse(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

/**
 * Hàm này sẽ được gọi từ Chrome Extension để tự động gửi dữ liệu.
 * Chrome Extension cần gọi hàm này với payload dữ liệu.
 */
function autoSendData(payload) {
  try {
    // Parse payload nếu cần thiết
    var data = JSON.parse(payload);

    // Tạo một đối tượng giả lập POST request
    var fakeEvent = {
      postData: {
        contents: JSON.stringify(data)
      }
    };

    // Gọi hàm doPost để xử lý dữ liệu
    var response = doPost(fakeEvent);

    // Trả về kết quả xử lý
    return response.getContent();
  } catch (err) {
    return jsonResponse({ status: "error", message: "Lỗi khi tự động gửi dữ liệu: " + err.toString() });
  }
}
