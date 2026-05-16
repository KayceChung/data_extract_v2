"""Cau hinh cho scraper nha xe."""

import json
import os
from pathlib import Path


def _load_json_object_env(name: str) -> dict:
    """Doc bien moi truong dang JSON object neu co."""
    raw = os.getenv(name, "").strip()
    if not raw:
        return {}

    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return {}

    if isinstance(value, dict):
        return value

    return {}


class Config:
    """Tap trung thong so cau hinh API, file va mapping field."""

    BASE_DIR = Path(__file__).resolve().parent

    # API 1 - Danh sach ve theo SDT
    API_TICKET_BASE = "https://vctrip.vexere.com/vctrip/code"
    COMP_ID = "46249"

    # API 2 - Chi tiet trip (v3)
    API_TRIP_DETAIL = "https://nhaxe.vexere.com/api/v3/trip/summary"
    
    # API 3 - Danh sach lai xe
    API_DRIVER_LIST = "https://nhaxe.vexere.com/api/v1/driver"

    # Auth - uu tien lay tu bien moi truong de de thay token ma khong sua source.
    AUTH_TOKEN = os.getenv("VEXERE_AUTH_TOKEN", "").strip()
    AUTH_COOKIE = _load_json_object_env("VEXERE_AUTH_COOKIE_JSON")

    # Loai route cho UI/extension.
    ROUTE_ALL_VALUE = "all"

    # API local cho extension goi vao.
    LOCAL_API_HOST = os.getenv("SCRAPER_API_HOST", "127.0.0.1")
    LOCAL_API_PORT = int(os.getenv("SCRAPER_API_PORT", "8000"))
    LOCAL_API_URL = os.getenv(
        "SCRAPER_API_URL",
        f"http://{LOCAL_API_HOST}:{LOCAL_API_PORT}",
    )

    # File
    INPUT_FILE = str(BASE_DIR / "input" / "input_cleaned.xlsx")
    OUTPUT_DIR = str(BASE_DIR / "output")
    OUTPUT_JSON = str(BASE_DIR / "output" / "ket_qua_backup.json")
    LOG_FILE = str(BASE_DIR / "output" / "scraper.log")

    # Ten cot Excel - KHONG thay doi
    COL_SDT = "SĐT"
    COL_NGAY = "Participation time"
    COL_BKS = "BKS"
    COL_LAI_XE = "Lái xe"
    COL_ROUTE_FROM = "Từ"
    COL_ROUTE_TO = "Đến"
    COL_ROUTE_NAME = "Tuyến"
    COL_DEPARTURE_TIME = "Giờ khởi hành"

    # Field name trong JSON response cua API 2 (v3)
    # ✏️ da xac nhan bang F12
    FIELD_BKS = "license_plate"  # tu vehicle.license_plate
    FIELD_LAI_XE = "fullname"  # tu driver.fullname (lookup tu driver id)

    # Timezone: trip_date UTC -> convert sang UTC+7
    TIMEZONE_OFFSET = 7

    # HTTP
    REQUEST_TIMEOUT = 15
    DELAY_BETWEEN = 0.5
    MAX_RETRY = 3
