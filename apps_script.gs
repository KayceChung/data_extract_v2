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
  "Ngay",
  "Trip ID",
  "Tuyen",
  "Tu",
  "Den",
  "Gio xuat ben",
  "Tai xe 1",
  "Tai xe 2",
  "BKS",
  "Cap nhat luc",
];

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

    // Lay danh sach trip_id da co de tranh trung lap
    var existingData = sheet.getDataRange().getValues();
    var existingTripKeys = new Set();
    for (var i = 1; i < existingData.length; i++) {
      var tripId = String(existingData[i][1]);
      var ngay = String(existingData[i][0]);
      existingTripKeys.add(ngay + "_" + tripId);
    }

    var now = new Date().toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" });
    var newRows = [];

    for (var j = 0; j < items.length; j++) {
      var item = items[j];
      var key = String(item.ngay || "") + "_" + String(item.trip_id || "");

      // Bo qua neu da ton tai (upsert = skip duplicate)
      if (existingTripKeys.has(key)) {
        continue;
      }

      newRows.push([
        item.ngay || "",
        item.trip_id || "",
        item.tuyen || "",
        item.tu || "",
        item.den || "",
        item.gio_xuat_ben || "",
        item.tai_xe_1 || "",
        item.tai_xe_2 || "",
        item.bks || "",
        now,
      ]);
    }

    if (newRows.length > 0) {
      var lastRow = sheet.getLastRow();
      sheet.getRange(lastRow + 1, 1, newRows.length, HEADERS.length).setValues(newRows);
    }

    return jsonResponse({
      status: "ok",
      message: "Da ghi " + newRows.length + " dong moi vao Sheet (" + (items.length - newRows.length) + " dong da ton tai, bo qua).",
      rows_written: newRows.length,
      rows_skipped: items.length - newRows.length,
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
