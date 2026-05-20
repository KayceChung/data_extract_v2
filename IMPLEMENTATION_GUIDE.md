# Giải Pháp Toàn Diện: Capture Và Đẩy Dữ Liệu Trip Lên Google Sheets

## Tổng Quan Giải Pháp

Vấn đề hiện tại: Chrome extension capture network requests nhưng **KHÔNG capture response body** (dữ liệu trip thực). Khi đẩy lên Google Sheets, dữ liệu không đầy đủ.

### Giải Pháp:
1. ✅ **Extension đã capture response data** - `page-hook.js` emit `VEXERE_TRIP_RESPONSE` với response body
2. ✅ **Background.js lưu trữ data** - Đã có handler `VEXERE_TRIP_RESPONSE` lưu vào `tripCaptureHistory`
3. ⏳ **Cần thêm: Endpoint API** - Server nhận dữ liệu captured + trả về format cho Sheets
4. ⏳ **Cần thêm: Update popup.js** - Gửi captured data lên server trước khi push Sheets

## Các File Cần Cập Nhật

### 1. server.py - Thêm Endpoint Mới
**Endpoint**: `POST /captured-trips`
- Nhận: dữ liệu trip capture từ extension
- Xử lý: validate, format cho Google Sheets
- Trả về: items formatted sẵn cho Sheets

### 2. popup.js - Update Push to Sheets
- Lấy captured data từ Chrome storage
- Gửi lên server endpoint mới
- Nhận formatted items
- Push lên Google Sheets

### 3. apps_script.gs - Cập nhật nếu cần
- Đã hỗ trợ format data hiện tại

## Cách Thực Hiện

### Bước 1: Thêm Endpoint Mới vào server.py
```python
class CapturedTripsRequest(BaseModel):
    items: List[Dict[str, Any]] = Field(..., description="Danh sách trip capture")
    ngay: Optional[str] = Field(default=None, description="Ngày")

@app.post("/captured-trips")
def process_captured_trips(payload: CapturedTripsRequest) -> Dict[str, Any]:
    # Validate và format items
    # Trả về formatted items cho Sheets
```

### Bước 2: Update popup.js
- Khi "Push to Sheet" được click
- Lấy `latestTripCapture` từ Chrome storage
- Gửi POST /captured-trips
- Nhận formatted items
- Push lên Google Sheets

### Bước 3: Test
- Mở extension popup
- Enable Network Capture
- Truy cập vexere.com, gọi API
- Click "Push to Sheet"
- Kiểm tra Google Sheet

## Dữ Liệu Từ Extension

Format dữ liệu lưu từ `background.js` (tripCaptureHistory):
```json
{
  "id": "timestamp_random",
  "captureDate": "18/05/2026",
  "url": "https://nhaxe.vexere.com/api/v1/trip/get_trips?...",
  "rowCount": 100,
  "statusCode": 200,
  "updatedAt": "2026-05-18T...",
  "source": "page-hook",
  "items": [
    {
      "ngay": "18/05/2026",
      "trip_id": "21980553",
      "tuyen": "Tuyến 1",
      "tu": "Điểm đi",
      "den": "Điểm đến",
      "gio_xuat_ben": "10:30",
      "tai_xe_1": "Tên lái xe 1",
      "tai_xe_2": "Tên lái xe 2",
      "bks": "51A-12345",
      "note": "Ghi chú"
    }
  ]
}
```

Format này **đã đúng** để đẩy lên Google Sheets!

## Tóm Tắt Tiếp Theo
Chúng ta chỉ cần:
1. Tạo endpoint `/captured-trips` trong server.py để validate + format lại nếu cần
2. Update popup.js để lấy data từ `latestTripCapture` và gửi server
3. Server trả về items có format đúng
4. popup.js nhận và push lên Google Sheets

Dữ liệu đã được capture và lưu, chỉ cần kết nối popup ↔ server ↔ sheets!
