"""Chuong trinh chinh tra cuu BKS va Lai xe theo SDT + ngay van hanh."""

from __future__ import annotations

import logging
import time
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from .api_client import VexereAPIClient
    from .config import Config
    from .file_handler import doc_excel, ghi_ket_qua_vao_excel, luu_json_backup
    from .models import TicketResult
    from .utils.date_utils import to_api_start_date, trip_date_to_vn_display
except ImportError:
    from api_client import VexereAPIClient
    from config import Config
    from file_handler import doc_excel, ghi_ket_qua_vao_excel, luu_json_backup
    from models import TicketResult
    from utils.date_utils import to_api_start_date, trip_date_to_vn_display


def setup_logging() -> None:
    """Khoi tao logging ra stdout va file output/scraper.log."""
    Path(Config.LOG_FILE).parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(logging.INFO)

    root.handlers.clear()

    file_handler = logging.FileHandler(Config.LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    root.addHandler(file_handler)
    root.addHandler(stream_handler)


def _collect_trip_dates(tickets: list[dict[str, Any]]) -> str:
    """Lay danh sach ngay trip_date de ghi chu khi khong khop ngay."""
    raw_dates: list[str] = []
    for t in tickets:
        trip_date = t.get("trip_date")
        if isinstance(trip_date, str) and trip_date:
            try:
                raw_dates.append(trip_date_to_vn_display(trip_date))
            except ValueError:
                raw_dates.append(trip_date.split("T")[0])

    if not raw_dates:
        return "Khong co trip_date trong danh sach ve"

    return ", ".join(sorted(set(raw_dates)))


def _is_unassigned_trip(detail: dict[str, Any]) -> bool:
    """True neu API2 tra ve trip hop le nhung chua gan xe/lai xe."""
    data = detail.get("data")
    if not isinstance(data, dict):
        return False

    trip_detail = data.get("detail")
    if not isinstance(trip_detail, dict) or not trip_detail:
        return False

    vehicle = trip_detail.get("vehicle")
    has_vehicle = isinstance(vehicle, dict) and bool(vehicle)

    drivers = trip_detail.get("drivers")
    has_driver = isinstance(drivers, list) and any(driver_id for driver_id in drivers)

    team_info = trip_detail.get("team_info")
    has_team_info = isinstance(team_info, str) and bool(team_info.strip())

    return not has_vehicle and not has_driver and not has_team_info


def run() -> int:
    """Thuc thi toan bo quy trinh doc file, goi API, ghi ket qua."""
    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("Bat dau xu ly file: %s", Config.INPUT_FILE)

    try:
        df = doc_excel(Config.INPUT_FILE)
    except Exception as exc:
        logger.exception("Khong the doc file Excel: %s", exc)
        return 1

    client = VexereAPIClient()
    
    # Co gang lay danh sach lai xe vao cache.
    # Neu API driver loi, van tiep tuc va fallback parse ten tu trip detail.team_info.
    if not client.get_drivers():
        logger.warning("Khong the lay danh sach lai xe, se fallback parse team_info tu trip detail")
    results: list[TicketResult] = []

    for row_index, row in df.iterrows():
        sdt = str(row[Config.COL_SDT])
        ngay = str(row[Config.COL_NGAY])

        result = TicketResult(
            row_index=int(row_index),
            sdt=sdt,
            ngay_van_hanh=ngay,
        )

        try:
            start_date = to_api_start_date(ngay)
            tickets = client.get_tickets_by_phone(sdt=sdt, start_date_str=start_date)
            if tickets is None:
                result.trang_thai = "LOI_API1"
                result.ghi_chu = "API 1 khong phan hoi hoac loi HTTP"
                results.append(result)
                continue

            if not tickets:
                result.trang_thai = "KHONG_CO_VE"
                result.ghi_chu = "Khong tim thay ve theo SDT"
                results.append(result)
                continue

            trip_id, trip_date, is_exact_match = client.find_trip_info_by_date(
                tickets=tickets,
                ngay_target=ngay,
            )
            if not trip_id:
                result.trang_thai = "KHONG_KHOP_NGAY"
                result.ghi_chu = (
                    f"Khong tim thay ve ngay {ngay}. Cac ngay co ve: {_collect_trip_dates(tickets)}"
                )
                results.append(result)
                continue

            result.trip_id = trip_id
            if not is_exact_match and trip_date:
                result.ghi_chu = (
                    f"Khong tim thay ve dung ngay {ngay}. "
                    f"Da chon ngay van hanh gan nhat: {trip_date_to_vn_display(trip_date)}. "
                    f"Cac ngay co ve: {_collect_trip_dates(tickets)}"
                )

            detail = client.get_trip_detail(trip_id=trip_id, trip_date=trip_date)
            if detail is None:
                result.trang_thai = "LOI_API2"
                if result.ghi_chu:
                    result.ghi_chu = f"{result.ghi_chu} | API 2 khong phan hoi hoac loi HTTP"
                else:
                    result.ghi_chu = "API 2 khong phan hoi hoac loi HTTP"
                results.append(result)
                continue

            bks, lai_xe = client.extract_bks_laixe(detail)
            result.bks = bks
            result.lai_xe = lai_xe

            if result.bks is None and result.lai_xe is None:
                if _is_unassigned_trip(detail):
                    if result.ghi_chu:
                        result.ghi_chu = f"{result.ghi_chu} | Trip chua gan xe/lai xe"
                    else:
                        result.ghi_chu = "Trip chua gan xe/lai xe"
                else:
                    result.trang_thai = "LOI_API2"
                    if result.ghi_chu:
                        result.ghi_chu = f"{result.ghi_chu} | Khong tim thay field. Keys root: {list(detail.keys())}"
                    else:
                        result.ghi_chu = f"Khong tim thay field. Keys root: {list(detail.keys())}"

            results.append(result)

        except Exception as exc:
            result.trang_thai = "LOI"
            result.ghi_chu = str(exc)
            results.append(result)
            logger.exception("Dong %s bi loi: %s", row_index + 2, exc)
        finally:
            time.sleep(Config.DELAY_BETWEEN)

    try:
        ghi_ket_qua_vao_excel(Config.INPUT_FILE, results)
    except Exception as exc:
        logger.exception("Khong the ghi ket qua vao Excel: %s", exc)

    try:
        luu_json_backup(results, Config.OUTPUT_JSON)
    except Exception as exc:
        logger.exception("Khong the luu JSON backup: %s", exc)

    status_counter = Counter(r.trang_thai for r in results)
    logger.info(
        "Tong ket | OK=%s | KHONG_KHOP_NGAY=%s | KHONG_CO_VE=%s | LOI_API1=%s | LOI_API2=%s | LOI=%s",
        status_counter.get("OK", 0),
        status_counter.get("KHONG_KHOP_NGAY", 0),
        status_counter.get("KHONG_CO_VE", 0),
        status_counter.get("LOI_API1", 0),
        status_counter.get("LOI_API2", 0),
        status_counter.get("LOI", 0),
    )

    error_rows = [r for r in results if r.trang_thai != "OK"]
    if error_rows:
        logger.info("Danh sach dong can kiem tra lai:")
        for r in error_rows:
            logger.info(
                "Excel row=%s | SDT=%s | Ngay=%s | Trang thai=%s | Ly do=%s",
                r.row_index + 2,
                r.sdt,
                r.ngay_van_hanh,
                r.trang_thai,
                r.ghi_chu,
            )

    logger.info("Da xu ly xong %s dong.", len(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
