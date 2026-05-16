# Huong dan chay scraper_nha_xe + Chrome extension

## 1. Cai lai dependencies

Mo PowerShell tai thu muc `B:\Thảo Nhi Test #4` va chay:

```powershell
& "b:/Thảo Nhi Test #4/.venv/Scripts/python.exe" -m pip install --upgrade pip
& "b:/Thảo Nhi Test #4/.venv/Scripts/python.exe" -m pip install -r "b:/Thảo Nhi Test #4/scraper_nha_xe/requirements.txt"
```

Neu ban muon cai rieng tung goi:

```powershell
& "b:/Thảo Nhi Test #4/.venv/Scripts/python.exe" -m pip install requests pandas openpyxl fastapi uvicorn
```

## 2. Chay server local

Di vao thu muc du an hoac goi truc tiep:

```powershell
& "b:/Thảo Nhi Test #4/.venv/Scripts/python.exe" "b:/Thảo Nhi Test #4/scraper_nha_xe/server.py"
```

Mac dinh server mo tai:

- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/report`

## 3. Load Chrome extension

1. Mo Chrome.
2. Truy cap `chrome://extensions`.
3. Bat `Developer mode`.
4. Chon `Load unpacked`.
5. Tro den thu muc `B:\Thảo Nhi Test #4\chrome_extension`.
6. Mo trang nha xe co request API.
7. Reload trang de extension bat `Authorization` trong Network.
8. Mo popup cua extension, nhap ngay van hanh, chon `all` o `Tu` va `Den` neu muon lay toan bo chuyen.

## 4. Cach lay report

Trong popup:

- `Backend URL`: de mac dinh `http://127.0.0.1:8000`
- `Ngay van hanh`: vi du `15/05/2026`
- Bam `Tai toan bo chang dang khai thac` de nap danh sach vao dropdown `Tu`/`Den`
- `Tu`: chon route tu dropdown hoac de `all`
- `Den`: chon route tu dropdown hoac de `all`
- `SDT`: co the de trong neu muon lay all chuyến trong ngay ma endpoint ho tro
- `Authorization`: se tu dong bat tu request Network, hoac ban paste thu cong neu can

Danh sach chang duoc lay tu endpoint `api/v3/company/<comp_id>/routes` nen day du cac chang dang khai thac.
Sau khi tai chang, popup se hien thi luon JSON RAW cua API de ban co the copy va xu ly tiep.
Khi nhap `Tu`/`Den` khac `all`, backend van uu tien dung `trip_id` (lay tu request `get_trips` ma extension da bat) de loc truoc, giup giam thoi gian xu ly.

## 5. JSON tra ve

API `POST /report` tra ve:

- `count`: so dong ket qua
- `items`: danh sach chuyen
- moi item co cac truong:
  - `trip_id`
  - `route_from`
  - `route_to`
  - `route_name`
  - `departure_time`
  - `bks`
  - `lai_xe`
  - `trang_thai`
  - `ghi_chu`

## 6. Luu y ve token

- Extension chi bat duoc `Authorization` khi request di qua Network cua trang nha xe.
- Neu token doi, reload lai trang va goi request lai de extension cap nhat token moi.
- Neu backend local chay port khac, doi `Backend URL` trong popup hoac set bien `SCRAPER_API_PORT` / `SCRAPER_API_URL`.

## 7. Du lieu trung gian

Cac du lieu trung gian duoc luu trong file JSON tai thu muc:

- `B:\Thảo Nhi Test #4\scraper_nha_xe\output.json`

Cac du lieu trung gian duoc chuyen sang JSON theo dinh dang:

- `{
  "id": 304788,
  "fullname": "Nguyễn Quang Nghĩa",
  "phone_info": "0867174178",
  "comp_id": "46249",
  "agent_id": "46321",
  "type": 2,
  "is_working": true,
  "created_date": "2026-01-14T14:02:02.000Z",
  "updated_date": "2026-01-14T14:02:02.000Z"
}`
