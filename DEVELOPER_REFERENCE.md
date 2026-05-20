# 🔧 Developer Reference: API Endpoints & Data Structures

## 📡 REST API Endpoint

### **POST /captured-trips**
Process captured trip items and format for Google Sheets.

#### **Request**
```http
POST /captured-trips HTTP/1.1
Host: localhost:8000
Content-Type: application/json
X-API-Key: your-api-key-optional

{
  "items": [
    {
      "ngay": "18/05/2026",
      "trip_id": "12345",
      "tuyen": "Hà Nội - Hải Phòng",
      "tu": "Hà Nội",
      "den": "Hải Phòng",
      "gio_xuat_ben": "10:30",
      "tai_xe_1": "Nguyễn Văn A",
      "tai_xe_2": "Trần Thị B",
      "bks": "51A-12345",
      "note": "Ghi chú thêm"
    }
  ],
  "capture_date": "18/05/2026",
  "source": "extension"
}
```

#### **Response (200 OK)**
```json
{
  "status": "ok",
  "message": "Da xu ly 1 item, tao 2 rows cho Google Sheets.",
  "count": 2,
  "capture_date": "18/05/2026",
  "source": "extension",
  "total_items": 1,
  "processed_via_server": true,
  "items": [
    ["12345", "18/05/2026", "12345", "Hà Nội - Hải Phòng", "Hà Nội", "Hải Phòng", "10:30", "Nguyễn Văn A", "51A-12345", "2026-05-18T10:30:00", "", ""],
    ["12345", "18/05/2026", "12345", "Hà Nội - Hải Phòng", "Hà Nội", "Hải Phòng", "10:30", "Trần Thị B", "51A-12345", "2026-05-18T10:30:00", "", ""]
  ]
}
```

#### **Response (400 Bad Request)**
```json
{
  "detail": "trip_id is required for all items"
}
```

---

## 💾 Chrome Storage Structures

### **tripCaptureHistory**
```javascript
[
  {
    id: "uuid-1",
    captureDate: "18/05/2026",
    url: "https://api.vexere.com/api/v1/trip/get_trips?from_date=18-05-2026&...",
    rowCount: 142,
    statusCode: 200,
    updatedAt: "2026-05-18T10:30:45.123Z",
    source: "page-hook",
    items: [
      {
        ngay: "18/05/2026",
        trip_id: "12345",
        tuyen: "Hà Nội - Hải Phòng",
        tu: "Hà Nội",
        den: "Hải Phòng",
        gio_xuat_ben: "10:30",
        tai_xe_1: "Nguyễn Văn A",
        tai_xe_2: "Trần Thị B",
        bks: "51A-12345",
        note: ""
      },
      // ... more items (max 1200 per day)
    ]
  },
  // ... more captures (max 10)
]
```

### **latestTripCapture**
```javascript
{
  id: "uuid-1",
  captureDate: "18/05/2026",
  url: "...",
  rowCount: 142,
  statusCode: 200,
  updatedAt: "2026-05-18T10:30:45.123Z",
  source: "page-hook",
  items: [/* same as in tripCaptureHistory */]
}
```

---

## 📨 Chrome Extension Message Format

### **VEXERE_TRIP_RESPONSE** (from page-hook.js to content.js)
```javascript
{
  type: "VEXERE_TRIP_RESPONSE",
  payload: {
    url: "https://api.vexere.com/api/v1/trip/get_trips?from_date=18-05-2026&...",
    responseData: {
      // Raw API response object
      data: {
        trips: [
          {
            trip_id: "12345",
            from_date: "18-05-2026",
            team_info: "1~2|288690|Nguyễn Văn A|091...|Trần Thị B|088...",
            vehicle_info: "Toyota|White|51A-12345|...",
            // ... more fields
          },
          // ... more trips
        ]
      }
    },
    statusCode: 200,
    updatedAt: "2026-05-18T10:30:45.123Z",
    source: "page-hook"
  }
}
```

### **VEXERE_TRIP_CAPTURE** (from page-hook.js to content.js)
```javascript
{
  type: "VEXERE_TRIP_CAPTURE",
  payload: {
    url: "https://api.vexere.com/api/v1/trip/get_trips?...",
    headers: {
      "Content-Type": "application/json",
      // ... other headers
    },
    body: "{ request body }",
    timestamp: "2026-05-18T10:30:45.123Z"
  }
}
```

---

## 🎨 Google Sheets Row Format

### **Array Format (12 Columns)**
```javascript
[
  0: ID,                    // Auto-generated or empty initially
  1: "18/05/2026",         // Ngay (date)
  2: "12345",              // Trip ID
  3: "Hà Nội - Hải Phòng", // Tuyen (route)
  4: "Hà Nội",             // Tu (from location)
  5: "Hải Phòng",          // Den (to location)
  6: "10:30",              // Gio xuat ben (departure time)
  7: "Nguyễn Văn A",       // Tai xe (driver)
  8: "51A-12345",          // BKS (license plate)
  9: "2026-05-18T10:30:00", // Cap nhat luc (last update)
  10: "",                   // Ghi chu (notes)
  11: "3 Lái 2 Xe"        // Loai luot (trip type - auto-classified)
]
```

### **Trip Type Classification**
- `"3 Lái 2 Xe"`: 2 rows for same trip → 2 drivers on 2 vehicles
- `"2 Lái"`: 2 drivers on same vehicle
- `"1 Lái"`: Single driver
- `""`: Unknown (let Sheets classify)

---

## 🔄 JavaScript Event Flow

### **In Page Context (page-hook.js)**
```javascript
// 1. Intercept fetch
window.fetch = function(url, options) {
  // Call original fetch
  // Clone response
  // Extract body
  // Emit VEXERE_TRIP_RESPONSE
  // Return response to page
}

// 2. Emit event
window.postMessage({
  type: "VEXERE_TRIP_RESPONSE",
  payload: { url, responseData, statusCode, source, updatedAt }
}, window.location.origin);

// 3. Result: Other scripts get the message
// (content.js listens via window.addEventListener)
```

### **In Content Script Context (content.js)**
```javascript
// 1. Listen to page messages
window.addEventListener("message", (event) => {
  if (event.data.type === "VEXERE_TRIP_RESPONSE") {
    // 2. Forward to extension
    chrome.runtime.sendMessage({
      type: "VEXERE_TRIP_RESPONSE",
      payload: event.data.payload
    });
  }
});
```

### **In Background Context (background.js)**
```javascript
// 1. Listen to content messages
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "VEXERE_TRIP_RESPONSE") {
    // 2. Extract trips from response
    const rows = extractTripRowsFromPayload(message.payload.responseData);
    
    // 3. Normalize to items
    const items = buildItemsFromRowsWithUrl(rows, captureDate, url);
    
    // 4. Store in Chrome storage
    upsertTripCaptureHistory({
      id: generateId(),
      captureDate: parseCaptureDateFromUrl(url),
      url: url,
      rowCount: rows.length,
      statusCode: message.payload.statusCode,
      updatedAt: new Date().toISOString(),
      source: "page-hook",
      items: items
    });
  }
});
```

---

## 🧮 Data Transformation Formulas

### **Parse Driver Names from team_info**
```
Format: "count~team|id|name|phone|team|id|name|phone"
Example: "1~2|288690|Nguyễn Văn A|091...|Trần Thị B|088..."

Parse:
1. Split by "~" → get team data (part 2)
2. Split by "|" → get fields
3. Index [2] = driver name 1
4. Index [5] = driver name 2 (if exists)
```

### **Extract License Plate from vehicle_info**
```
Format: "brand|color|plate|..."
Example: "Toyota|White|51A-12345|..."

Parse:
1. Split by "|"
2. Find part containing "-" and digits
3. Match pattern: /^[0-9A-Z]+-\d+/
4. If found, use it
5. Else use second part as fallback
```

### **Parse Location from area_info**
```
Format: "area_id|area_name|..."
Example: "1|Hà Nội|..."

Parse:
1. Split by "|"
2. Index [1] = location name
3. Default to empty string if not found
```

### **Parse Date from URL Query**
```
Supported formats:
- dd-mm-yyyy (e.g., "18-05-2026")
- yyyy-mm-dd (e.g., "2026-05-18")
- dd/mm/yyyy (e.g., "18/05/2026")

Output: "dd/mm/yyyy" (standardized)
```

---

## 🧪 Test Cases

### **Test 1: Single Driver**
```javascript
Input:  { trip_id: "123", tai_xe_1: "A" }
Output: 1 row
Expected: [ID, ngay, "123", tuyen, tu, den, time, "A", bks, ...]
```

### **Test 2: Two Drivers**
```javascript
Input:  { trip_id: "123", tai_xe_1: "A", tai_xe_2: "B" }
Output: 2 rows
Expected: 
  [ID, ngay, "123", tuyen, tu, den, time, "A", bks, ...]
  [ID, ngay, "123", tuyen, tu, den, time, "B", bks, ...]
```

### **Test 3: No Driver**
```javascript
Input:  { trip_id: "123" }
Output: 1 row
Expected: [ID, ngay, "123", tuyen, tu, den, time, "", bks, ...]
```

### **Test 4: Empty trip_id**
```javascript
Input:  { trip_id: "", tai_xe_1: "A" }
Output: Skip item (validation)
Expected: Item not added to output
```

### **Test 5: Null Response Data**
```javascript
Input:  response: null
Output: Handle gracefully
Expected: No error, empty items array
```

---

## 🔐 Authentication

### **API Key (Optional)**
- Location: `X-API-Key` header or query param
- Config: `Config.API_KEY` in server.py
- Usage: All endpoints check via `Depends(_check_api_key)`

### **CORS**
- Enabled for: `["*"]` (all origins)
- Reason: Extension can POST from any domain
- Can be restricted to specific origins if needed

---

## ⚡ Performance Notes

### **Storage Limits**
- `tripCaptureHistory`: Max 10 captures
- Items per capture: Max 1200 per day
- Total storage: ~10MB for full history

### **Processing Time**
- Extract trip rows: ~10ms per 100 items
- Normalize items: ~5ms per 100 items
- HTTP request: ~500ms (network dependent)
- Google Sheets write: ~2s for 100 rows

### **Optimizations**
- Use `response.clone()` to avoid consuming response stream
- Async processing to avoid blocking page
- Storage chunking to manage size
- Batch insertion to Sheets (multiple rows in single request)

---

## 🐛 Debugging Tips

### **Enable Console Logging**
```javascript
// In page-hook.js
console.log("🔴 Response captured:", url, statusCode);

// In background.js
console.log("🔵 Items extracted:", items.length);

// In popup.js
console.log("🟢 Pushing to Sheets...", items.length, "rows");
```

### **Check Storage**
```javascript
// In browser console
chrome.storage.local.get(null, (items) => {
  console.log("Storage contents:", items);
});
```

### **Monitor Network**
```javascript
// F12 → Network tab → Filter by get_trips
// Should see request with response body visible
```

### **Test API Endpoint**
```bash
# Test backend endpoint
curl -X POST http://localhost:8000/captured-trips \
  -H "Content-Type: application/json" \
  -d @test_payload.json

# Test with verbose output
curl -v -X POST http://localhost:8000/captured-trips ...
```

---

## 📖 Code Location Reference

| Component | File | Lines | Function |
|-----------|------|-------|----------|
| Response capture | page-hook.js | 50-100 | emitTripResponse() |
| Fetch intercept | page-hook.js | 10-50 | window.fetch patch |
| Message forward | content.js | 20-40 | window.postMessage listener |
| Message handler | background.js | 200-300 | chrome.runtime.onMessage |
| Extract trips | background.js | 350-450 | extractTripRowsFromPayload() |
| Normalize items | background.js | 500-600 | buildItemsFromRowsWithUrl() |
| API endpoint | server.py | 1100-1200 | @app.post("/captured-trips") |
| Push function | popup.js | 675-770 | pushCapturedTripsToSheet() |
| Event listener | popup.js | 905-930 | pushToSheetButton addEventListener |

---

## 🚀 Deployment Checklist

- [x] Code reviewed
- [x] All files syntax checked
- [x] Error handling implemented
- [x] Storage structure defined
- [x] API endpoint documented
- [x] Chrome extension ready
- [x] Backend endpoint ready
- [x] UI integration complete
- [x] Documentation complete
- [ ] User testing (pending)
- [ ] Performance optimization (future)
- [ ] Analytics tracking (future)

---

**Last Updated**: 2026-05-18  
**Version**: 1.0 (Initial Implementation)  
**Status**: Ready for Testing ✅
