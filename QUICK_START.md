# ⚡ Quick Start: Sử Dụng Giải Pháp Capture & Push Trips

## 📦 Prerequisites

Đảm bảo bạn có:
- ✅ Chrome Extension đã load (check popup.js, background.js, page-hook.js up-to-date)
- ✅ FastAPI Server chạy (check server.py có `/captured-trips` endpoint)
- ✅ Google Sheets configured (have Web App URL từ Apps Script)
- ✅ Network capture enabled trong extension

---

## 🚀 Bắt Đầu (5 phút)

### **Bước 1: Chuẩn Bị (1 phút)**

1. Mở Chrome → Extension Popup
2. Paste Google Sheets Web App URL vào "Google Sheets Web App URL" field:
   ```
   https://script.google.com/macros/s/AKfycbyL6ciqQOtp1cbcbLVnYd_WMvZg4pwUXQzUQg-1mtO9ny91iIMA4mJA9nGO02XCI5BSzA/exec
   ```
3. Click "Bat doc network" (Enable Network Capture)

### **Bước 2: Trigger Capture (2 phút)**

1. Open new tab → https://nhaxe.vexere.com/bus-management-ver2
2. Login with account
3. Chọn ngày, chọn tuyen, click "Xem danh sách chuyến xe"
4. Wait for API requests to complete (check Network tab)
5. Should see: "Snapshot moi nhat" metadata updated in popup

### **Bước 3: Verify Data (1 phút)**

Back in popup:
1. Should see capture date, row count, update time
2. Click "Nap tu snapshot" → See list of routes
3. Or click "Trich xuat JSON tu du lieu da bat" → See trip details

### **Bước 4: Push to Sheets (1 phút)**

1. Click "Day len Google Sheet"
2. Extension will:
   - Get captured trips from storage
   - Send to `/captured-trips` endpoint (optional)
   - Format for Google Sheets
   - Push data
3. See result in popup output

### **Bước 5: Verify in Sheets (2 phút)**

1. Open your Google Sheet
2. Go to "Chuyen xe" tab
3. Should see new rows with:
   - Ngay, Trip ID, Tuyen, Tu, Den
   - Gio xuat ben, Tai xe, BKS
   - Cap nhat luc, Ghi chu, Loai luot

---

## ✅ Checklist: Verify Everything Works

- [ ] Extension popup shows captured data count
- [ ] Google Sheets Web App URL is set
- [ ] Clicking "Day len Google Sheet" doesn't show error
- [ ] Google Sheet has new rows
- [ ] Rows have all required columns (12 columns)
- [ ] Trip ID, drivers, BKS are populated
- [ ] No duplicate rows

---

## 🔧 Common Issues

### **Issue 1: "Chua co snapshot get_trips"**
```
❌ Problem: No captured data
✅ Fix:
1. Make sure network capture is enabled ("Bat doc network" button)
2. Reload vexere.com tab
3. Trigger get_trips API (select date, route, click search)
4. Check Network tab shows get_trips request
5. Back to popup - should see metadata
```

### **Issue 2: "Khong the day len Sheet"**
```
❌ Problem: Push failed
✅ Fix:
1. Check Google Sheets Web App URL is correct
2. Make sure Google Sheet tab name is exactly "Chuyen xe"
3. Try manual test:
   - Click "Trich xuat JSON tu du lieu da bat"
   - See items in output
   - If no items → no captured data
4. Check server logs if using backend
```

### **Issue 3: Data not appearing in Sheet**
```
❌ Problem: Rows not written
✅ Fix:
1. Check Google Sheet has tab "Chuyen xe"
2. Check columns are in correct order
3. Try push again with different data
4. Check Apps Script execution logs in Google Sheet
```

### **Issue 4: Backend Server Error (502)**
```
❌ Problem: Server not responding
✅ Fix:
1. Check server is running:
   python -m scraper_nha_xe.server
2. Check server logs for errors
3. Try without backend (will still work)
4. Verify /captured-trips endpoint exists:
   curl http://localhost:8000/health
```

---

## 📊 Expected Output

When you click "Day len Google Sheet", you should see:
```json
{
  "status": "ok",
  "message": "Da day du lieu captured len Google Sheet thanh cong.",
  "rows_written": 5,
  "rows_updated": 0,
  "rows_skipped": 0,
  "capture_date": "18/05/2026",
  "total_items": 5,
  "processed_via_server": false
}
```

---

## 🎓 Understanding the Flow

### **In Plain English**

1. **Extension captures** network traffic from vexere.com
2. **page-hook.js intercepts** API responses and extracts trip data
3. **Background.js stores** the captured data locally
4. **popup.js retrieves** stored data when you click "Push"
5. **Optional: Server processes** data to ensure correct format
6. **Google Apps Script receives** and writes to Sheet

### **Data Format Journey**

```
API Response (nested JSON)
    ↓
page-hook.js extracts rows array
    ↓
background.js normalizes to items
    ↓
localStorage (tripCaptureHistory)
    ↓
popup.js retrieves (latestTripCapture.items)
    ↓
Optional: /captured-trips converts to array format
    ↓
Google Apps Script receives array
    ↓
Google Sheet displays rows
```

---

## 💡 Tips & Tricks

### **Tip 1: Multiple Captures**
- Each time you trigger get_trips API, new capture is saved
- All captures kept in `tripCaptureHistory`
- Latest one used by default (in `latestTripCapture`)

### **Tip 2: Manual Extraction**
- Don't need to use backend - extension can format data directly
- Backend is optional, used only if URL available
- If offline, can still push captured data to Sheets

### **Tip 3: Debugging**
- Open popup DevTools: right-click extension popup → "Inspect popup"
- Open background DevTools: Extension page → "background.js" → click
- Console logs will show capture events, storage operations, push results

### **Tip 4: Large Datasets**
- Can capture multiple days and push together
- Each row is max ~1KB, so 1000 rows = ~1MB
- Google Sheets has limits (~10M cells per sheet)

---

## 🔄 Complete Workflow (Real Example)

```
[9:00 AM]
1. Open Extension → Set Google Sheets URL
2. Click "Bat doc network"
3. Open vexere.com → Select date 18/05/2026, search trips
4. See: "Snapshot: 18/05/2026; 142 rows; updated 9:01"

[9:01 AM]
5. Click "Trich xuat JSON tu du lieu da bat"
6. See: 142 items extracted from capture

[9:02 AM]
7. Click "Day len Google Sheet"
8. Extension processes and pushes to Sheets
9. See: "rows_written: 142"

[9:03 AM]
10. Open Google Sheet → see 142 new rows added
11. Columns: ID, Ngay, Trip ID, Tuyen, Tu, Den, Gio xuat ben, Tai xe, BKS, Cap nhat luc, Ghi chu, Loai luot
12. ✅ Done!
```

---

## 📞 Need Help?

If something doesn't work:
1. Check browser console for errors
2. Check extension background logs
3. Verify all files are up-to-date
4. Check Google Sheet tabs and columns
5. Try with fresh captured data (reload vexere tab)

---

## 🎉 Success!

Once you see data in Google Sheet, the solution is working! 
- You can now automate data extraction from Vexere
- Push to Sheets as often as you need
- All data captured locally for privacy
