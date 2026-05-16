"""Tien ich xu ly ngay thang cho du lieu Excel va API."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

try:
    from ..config import Config
except ImportError:
    from config import Config


def fix_date(d: str) -> str:
    """Chuan hoa ngay tu Excel ve dd/mm/yyyy."""
    raw = str(d).strip()
    if not raw or raw.lower() in {"nan", "nat", "none"}:
        raise ValueError("Gia tri ngay rong hoac khong hop le")

    # Xu ly date-time string co kem gio: lay phan ngay truoc
    raw = raw.split(" ")[0]

    # Ho tro format ISO: yyyy-mm-dd
    if "-" in raw:
        try:
            dt = datetime.strptime(raw, "%Y-%m-%d")
            return dt.strftime("%d/%m/%Y")
        except ValueError:
            pass

    parts = raw.split("/")
    if len(parts) != 3:
        raise ValueError(f"Ngay khong dung dinh dang: {d}")

    p1, p2, p3 = int(parts[0]), int(parts[1]), int(parts[2])
    if p2 > 12:
        dt = datetime(p3, p1, p2)
    else:
        dt = datetime(p3, p2, p1)

    return dt.strftime("%d/%m/%Y")


def to_api_start_date(ngay_ddmmyyyy: str) -> str:
    """Doi ngay dd/mm/yyyy sang yyyy-mm-dd 00:00:00 cho API 1."""
    dt = datetime.strptime(ngay_ddmmyyyy, "%d/%m/%Y")
    return dt.strftime("%Y-%m-%d 00:00:00")


def parse_target_date(ngay_ddmmyyyy: str) -> date:
    """Parse ngay dd/mm/yyyy thanh doi tuong date."""
    return datetime.strptime(ngay_ddmmyyyy, "%d/%m/%Y").date()


def trip_date_to_vn_datetime(trip_date_utc: str) -> datetime:
    """Doi trip_date UTC sang datetime theo gio Viet Nam."""
    if not trip_date_utc:
        raise ValueError("trip_date_utc rong")

    utc_plus_7 = timezone(timedelta(hours=Config.TIMEZONE_OFFSET))
    iso_str = trip_date_utc.replace("Z", "+00:00")
    dt_utc = datetime.fromisoformat(iso_str)

    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)

    return dt_utc.astimezone(utc_plus_7)


def trip_date_to_vn_date(trip_date_utc: str) -> date:
    """Doi trip_date UTC sang ngay theo gio Viet Nam."""
    return trip_date_to_vn_datetime(trip_date_utc).date()


def trip_date_to_vn_display(trip_date_utc: str, fmt: str = "%Y-%m-%d") -> str:
    """Format trip_date UTC thanh chuoi ngay theo gio Viet Nam."""
    return trip_date_to_vn_datetime(trip_date_utc).strftime(fmt)


def trip_date_matches(trip_date_utc: str, ngay_target: str) -> bool:
    """So khop trip_date UTC voi ngay van hanh theo gio Viet Nam."""
    if not trip_date_utc:
        return False

    ngay_vn = trip_date_to_vn_datetime(trip_date_utc).strftime("%d/%m/%Y")
    return ngay_vn == ngay_target


def to_trip_summary_params(trip_date_utc: str) -> tuple[str, str]:
    """Doi trip_date UTC sang (date, time) gio Viet Nam cho API v3/trip/summary."""
    dt_vn = trip_date_to_vn_datetime(trip_date_utc)
    return dt_vn.strftime("%Y-%m-%d"), dt_vn.strftime("%H:%M")
