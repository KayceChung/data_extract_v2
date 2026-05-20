# 🚀 Giải Pháp Toàn Diện: Capture Và Đẩy Dữ Liệu Trip Lên Google Sheets

## 📋 Tóm Tắt Giải Pháp

Vấn đề **cũ**: Chrome extension capture request metadata nhưng không capture **response body** (dữ liệu trip thực tế).  
Kết quả: Khi đẩy lên Google Sheets, dữ liệu không đầy đủ.

### ✅ Giải Pháp Đã Implement

#### **1. Tầng Capture (Chrome Extension)**
- ✅ **page-hook.js**: Đã capture response body từ API
  - Intercept `window.fetch()` và `XMLHttpRequest`
  - Extract full response body (dữ liệu trip)
  - Emit `VEXERE_TRIP_RESPONSE` message với response data

- ✅ **content.js**: Forward messages
  - Listen `VEXERE_TRIP_RESPONSE` từ page
  - Forward qua `chrome.runtime.sendMessage` to background

- ✅ **background.js**: Store trip data
  - Handler cho `VEXERE_TRIP_RESPONSE` message
  - Extract trip details từ response
  - Store trong `tripCaptureHistory` (localStorage)
  - Keep `latestTripCapture` cho quick access

#### **2. Tầng Backend (FastAPI Server)**
- ✅ **Endpoint mới**: `POST /captured-trips`
  - Accept: Trip items captured từ extension
  - Process: Validate, format cho Google Sheets
  - Return: Array format ready for Sheets
  
```python
# Format input từ extension:
{
  "items": [
    {
      "ngay": "18/05/2026",
      "trip_id": "12345",
      "tuyen": "Hà Nội - Hải Phòng",
      "tu": "Hà Nội",
      "den": "Hải Phòng",
      "gio_xuat_ben": "10:30",
      "tai_xe_1": "Tên Lái Xe 1",
      "tai_xe_2": "Tên Lái Xe 2",
      "bks": "51A-12345",
      "note": ""
    }
  ],
  "capture_date": "18/05/2026",
  "source": "extension"
}

# Format output cho Sheets:
{
  "status": "ok",
  "count": 2,
  "items": [
    ["12345", "18/05/2026", "12345", "Hà Nội - Hải Phòng", "Hà Nội", "Hải Phòng", "10:30", "Lái Xe 1", "51A-12345", "2026-05-18T10:30:00", "", ""],
    ["12345", "18/05/2026", "12345", "Hà Nội - Hải Phòng", "Hà Nội", "Hải Phòng", "10:30", "Lái Xe 2", "51A-12345", "2026-05-18T10:30:00", "", ""]
  ]
}
```

#### **3. Tầng UI (Extension Popup)**
- ✅ **Hàm mới**: `pushCapturedTripsToSheet()`
  - Lấy `latestTripCapture` từ Chrome storage
  - **Optional**: Gửi qua `/captured-trips` endpoint để process
  - Format items cho Google Sheets
  - Push qua Google Apps Script

- ✅ **Smart Button**: "Day len Google Sheet"
  - Auto detect: Có captured data? → Dùng `pushCapturedTripsToSheet()`
  - Fallback: Không có? → Dùng JSON output từ extract

---

## 🔄 Quy Trình Hoạt Động

### **Bước 1: Capture Network Data**
```
1. Mở Extension Popup
2. Click "Bat doc network" (Enable Network Capture)
3. Mở tab https://nhaxe.vexere.com
4. Page tự động trigger get_trips request
5. Background.js capture response body
6. Data được lưu vào tripCaptureHistory
```

### **Bước 2: View Captured Data** 
```
1. Popup tự động update "Snapshot moi nhat" metadata
2. Có thể "Nap tu snapshot" để xem danh sách tuyen
3. Hay "Trich xuat JSON tu du lieu da bat" để xem chi tiết
```

### **Bước 3: Push to Google Sheets**
```
1. Click "Day len Google Sheet"
2. Extension:
   - Lấy latestTripCapture từ storage
   - Gửi POST /captured-trips tới server (optional)
   - Server process & format for sheets
   - Push qua Google Apps Script
3. Google Sheets:
   - Receive data từ Apps Script
   - Insert rows
   - Return result (rows_written, rows_updated, etc.)
```

---

## 📁 Files Được Cập Nhật

### **1. scraper_nha_xe/server.py**
- ✅ Thêm `CapturedTripItem` model
- ✅ Thêm `CapturedTripsRequest` model  
- ✅ Thêm endpoint `POST /captured-trips`

```python
class CapturedTripItem(BaseModel):
    ngay: Optional[str] = ""
    trip_id: str
    tuyen: Optional[str] = ""
    tu: Optional[str] = ""
    den: Optional[str] = ""
    gio_xuat_ben: Optional[str] = ""
    tai_xe_1: Optional[str] = ""
    tai_xe_2: Optional[str] = ""
    bks: Optional[str] = ""
    note: Optional[str] = ""

@app.post("/captured-trips")
def process_captured_trips(payload: CapturedTripsRequest):
    # Validate + format items cho Sheets
    # Return formatted array items
```

### **2. chrome_extension/popup.js**
- ✅ Thêm hàm `pushCapturedTripsToSheet()`
  - Get `latestTripCapture` từ storage
  - Send POST `/captured-trips` (with optional backend URL)
  - Convert items to array format
  - Push to Google Sheets

- ✅ Update event listener trên pushToSheetButton
  - Check có captured data?
  - If yes → Use `pushCapturedTripsToSheet()`
  - If no → Use `pushToSheet()` (existing JSON)

### **3. chrome_extension/background.js** 
- ✅ Đã có handler cho `VEXERE_TRIP_RESPONSE`
  - Extract trip rows từ response body
  - Build items từ rows
  - Store vào `tripCaptureHistory`

### **4. chrome_extension/page-hook.js**
- ✅ Đã emit `VEXERE_TRIP_RESPONSE` events
  - Capture response body
  - Send message with `{ url, responseData, statusCode, source, updatedAt }`

---

## 🧪 Cách Test Giải Pháp

### **Test Setup**
1. Mở Chrome DevTools trên Extension (right-click → Inspect)
2. Mở Chrome DevTools trên Page (F12 trên vexere.com tab)
3. Check Network tab
4. Check Console logs

### **Test Step 1: Verify Capture Works**
```javascript
// In Chrome DevTools Console (on vexere.com page):
window.addEventListener('message', (event) => {
  if (event.data.type === 'VEXERE_TRIP_RESPONSE') {
    console.log('✅ Response captured:', event.data.payload);
  }
});

// Then trigger get_trips API call on page
```

### **Test Step 2: Verify Storage**
```javascript
// In Extension Service Worker console:
chrome.storage.local.get(['latestTripCapture', 'tripCaptureHistory'], (items) => {
  console.log('Latest:', items.latestTripCapture);
  console.log('History:', items.tripCaptureHistory);
});
```

### **Test Step 3: Verify Backend Processing**
```bash
# Test endpoint locally:
curl -X POST http://localhost:8000/captured-trips \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {
        "ngay": "18/05/2026",
        "trip_id": "12345",
        "tuyen": "Tuyến 1",
        "tu": "Điểm đi",
        "den": "Điểm đến",
        "gio_xuat_ben": "10:30",
        "tai_xe_1": "Lái xe 1",
        "tai_xe_2": "Lái xe 2",
        "bks": "51A-12345",
        "note": ""
      }
    ],
    "capture_date": "18/05/2026",
    "source": "extension"
  }'
```

### **Test Step 4: End-to-End Test**
1. Open extension popup
2. Click "Bat doc network"
3. Open vexere.com in new tab
4. Wait for get_trips to complete
5. Back to popup - should see metadata updated
6. Configure Google Sheets URL
7. Click "Day len Google Sheet"
8. Check Google Sheet for new rows

---

## 🐛 Troubleshooting

| Vấn đề | Giải Pháp |
|-------|----------|
| "Chua co snapshot get_trips" | Enable network capture, reload vexere page, check get_trips was called |
| Server response 401 | Check API key in backend config |
| Items not appearing in Sheet | Verify Google Apps Script URL, check Sheet tab name = "Chuyen xe" |
| Capture empty data | Check page-hook.js is injected, verify API returns data |
| Backend 502 error | Check server is running, verify URL is correct |

---

## 📊 Data Flow Diagram

```
┌─────────────────────────┐
│   Vexere.com Page       │
│   (fetch get_trips)     │
└────────────┬────────────┘
             │ Response body
             ▼
┌─────────────────────────┐
│   page-hook.js          │
│   (intercept)           │
└────────────┬────────────┘
             │ VEXERE_TRIP_RESPONSE
             ▼
┌─────────────────────────┐
│   content.js            │
│   (forward)             │
└────────────┬────────────┘
             │ chrome.runtime.sendMessage
             ▼
┌─────────────────────────┐
│   background.js         │
│   (extract + store)     │
└────────────┬────────────┘
             │ tripCaptureHistory
             ▼
         Chrome Storage
        (latestTripCapture)
             │
             ▼
┌─────────────────────────┐
│   popup.js              │
│   (pushCapturedTrips)   │
└────────────┬────────────┘
             │ POST /captured-trips
             ▼
┌─────────────────────────┐
│   FastAPI Server        │
│   (format for sheets)   │
└────────────┬────────────┘
             │ JSON formatted items
             ▼
┌─────────────────────────┐
│   Google Apps Script    │
│   (insert rows)         │
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│   Google Sheet          │
│   (Chuyen xe tab)       │
└─────────────────────────┘
```

---

## 🎯 Success Criteria

✅ Response body được capture từ API  
✅ Data được lưu trong tripCaptureHistory  
✅ Backend endpoint format data cho Sheets  
✅ Popup có thể push captured data to Sheets  
✅ Google Sheet nhận và display dữ liệu đầy đủ  
✅ Mỗi trip có: ngay, trip_id, tuyen, drivers, BKS, etc.  

---

## 📝 Notes

- Backend URL tự động detect từ Chrome storage (do background.js lưu)
- Nếu không tìm được backend, sẽ push direct từ extension (fallback safe)
- Google Apps Script side xử lý: split 2 drivers thành 2 rows, classify trip type, etc.
- Network capture không ảnh hưởng performance - dùng chrome.webRequest API
- Dữ liệu stored locally - không gửi bên ngoài nếu không cần

---

## 🚀 Kế Tiếp

Nếu cần thêm:
1. **Analytics**: Track capture success rate, data quality
2. **UI improvements**: Show captured item count, preview rows
3. **Auto-push**: Schedule automatic push to Sheets at intervals
4. **Filtering**: Allow user to filter items trước push
5. **Error recovery**: Retry failed pushes, queue mechanism
