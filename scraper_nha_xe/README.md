# scraper_nha_xe

Tu dong tra cuu BKS va Lai xe tu API noi bo Vexere dua tren file Excel chua SDT + ngay van hanh.

## 1. Cau truc du an

```
scraper_nha_xe/
├── main.py
├── config.py
├── models.py
├── api_client.py
├── file_handler.py
├── utils/
│   ├── __init__.py
│   ├── date_utils.py
│   └── sdt_utils.py
├── input/
│   └── input_cleaned.xlsx
├── output/
├── requirements.txt
└── README.md
```

## 2. Cai dat

```bash
cd scraper_nha_xe
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 3. Chuan bi file input

Dat file vao duong dan:

- `input/input_cleaned.xlsx`

Cot bat buoc trong Excel (khong doi ten):

- `SĐT`
- `BKS`
- `Lái xe`
- `Participation time`

## 4. Lay AUTH_TOKEN tu F12

1. Dang nhap trang nha xe co quyen goi API.
2. Mo DevTools (F12) -> tab `Network`.
3. Goi lai 1 request API bat ky (reload trang hoac thao tac tim trip).
4. Chon request -> tab `Headers`.
5. Copy gia tri `Authorization`.
6. Gan vao `Config.AUTH_TOKEN` trong `config.py` hoac set bien moi truong `VEXERE_AUTH_TOKEN`.

Neu ban dung Chrome extension moi tao, token se tu dong duoc bat tu request Network va gui ve API local.

Neu he thong dung cookie thay vi token:

1. Vao tab `Application` -> `Cookies`.
2. Copy cac key quan trong.
3. Gan vao `Config.AUTH_COOKIE` (dict) trong `config.py`.

Vi du set token tam thoi tren PowerShell:

```powershell
$env:VEXERE_AUTH_TOKEN = "Bearer <token-moi>"
```

## 5. Xac nhan endpoint API 2 bang F12

Gia tri mac dinh trong code:

- `https://nhaxe.vexere.com/api/trips/{trip_id}`

Can xac nhan lai endpoint thuc te:

1. Mo chi tiet 1 chuyen tren web nha xe.
2. F12 -> `Network` -> loc theo `trip`.
3. Tim request chua `trip_id` va tra ve thong tin BKS/lai xe.
4. Cap nhat `Config.API_TRIP_DETAIL` neu can.

Dong thoi xac nhan ten field BKS/Lai xe trong response JSON va cap nhat:

- `Config.FIELD_BKS`
- `Config.FIELD_LAI_XE`

Tat ca cho can xac nhan deu da danh dau trong code voi comment:

- `# ✏️ xac nhan bang F12 > Network tab`

## 6. Chay chuong trinh

```bash
python main.py
```

Sau khi chay:

- Cap nhat truc tiep vao file `input/input_cleaned.xlsx` (chi dong `OK`).
- Tao backup JSON o `output/ket_qua_backup.json`.
- Tao log o `output/scraper.log`.

## 7. Chay API local cho extension

```bash
python server.py
```

API se mo o `http://127.0.0.1:8000` mac dinh.

Endpoint chinh:

- `GET /health`
- `POST /report`

Body mau:

```json
{
	"ngay": "15/05/2026",
	"sdt": null,
	"route_from": "all",
	"route_to": "all",
	"auth_token": "Bearer <token-tu-Network>"
}
```

## 8. Cai extension Chrome

- Thu muc: `chrome_extension/`
- Vao `chrome://extensions`
- Bat `Developer mode`
- Chon `Load unpacked`
- Tro den thu muc `chrome_extension`

## 9. Luong lay du lieu all

Khi chon `all` cho ca `Tu` va `Den`, backend se bo qua filter route va tra ve toan bo chuyen lay duoc theo ngay.

## 10. Bang trang thai

- `OK`: Tim thay trip va lay duoc BKS/Lai xe (hoac mot trong hai gia tri).
- `KHONG_KHOP_NGAY`: Co ve nhung khong co ve nao khop ngay van hanh (sau khi doi UTC sang UTC+7).
- `KHONG_CO_VE`: API 1 khong tra ve ve nao theo SDT.
- `LOI_API1`: Loi goi API 1 sau retry.
- `LOI_API2`: Loi goi API 2 hoac khong tim thay field BKS/Lai xe trong response.
- `LOI`: Loi ngoai le khac tren tung dong.

## 11. Test rieng api_client.py

Test API 1:

```bash
python api_client.py api1 --phone 6309393171712 --start-date "2026-01-28 00:00:00"
```

Test API 2:

```bash
python api_client.py api2 --trip-id 21980770
```
