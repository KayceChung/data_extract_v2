"""Logic tao report tu API Vexere cho batch Excel va API local."""

from __future__ import annotations

import logging
from typing import Any, Optional

try:
    from .api_client import VexereAPIClient
    from .config import Config
    from .models import TicketResult
    from .utils.date_utils import to_api_start_date, trip_date_to_vn_display
except ImportError:
    from api_client import VexereAPIClient
    from config import Config
    from models import TicketResult
    from utils.date_utils import to_api_start_date, trip_date_to_vn_display

LOGGER = logging.getLogger(__name__)


def _collect_trip_dates(tickets: list[dict[str, Any]]) -> str:
    """Lay danh sach ngay trip_date de ghi chu khi khong khop ngay."""
    raw_dates: list[str] = []
    for ticket in tickets:
        trip_date = ticket.get("trip_date")
        if isinstance(trip_date, str) and trip_date:
            try:
                raw_dates.append(trip_date_to_vn_display(trip_date))
            except ValueError:
                raw_dates.append(trip_date.split("T")[0])

    if not raw_dates:
        return "Khong co trip_date trong danh sach ve"

    return ", ".join(sorted(set(raw_dates)))


def _is_unassigned_trip(detail: dict[str, Any]) -> bool:
    """True neu API tra ve trip hop le nhung chua gan xe/lai xe."""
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


def build_single_row_result(
    client: VexereAPIClient,
    sdt: str,
    ngay: str,
    row_index: int,
    route_from: Optional[str] = None,
    route_to: Optional[str] = None,
    trip_ids: Optional[set[str]] = None,
) -> TicketResult:
    """Xu ly 1 dong Excel theo SDT + ngay van hanh."""
    result = TicketResult(
        row_index=row_index,
        sdt=sdt,
        ngay_van_hanh=ngay,
    )

    start_date = to_api_start_date(ngay)
    tickets = client.get_tickets_for_query(
        start_date_str=start_date,
        sdt=sdt or None,
        route_from=route_from,
        route_to=route_to,
        trip_ids=trip_ids,
    )
    if tickets is None:
        result.trang_thai = "LOI_API1"
        result.ghi_chu = "API 1 khong phan hoi hoac loi HTTP"
        return result

    if not tickets:
        result.trang_thai = "KHONG_CO_VE"
        result.ghi_chu = "Khong tim thay ve theo SDT"
        return result

    ticket, trip_id, trip_date, is_exact_match = client.find_trip_ticket_by_date(
        tickets=tickets,
        ngay_target=ngay,
    )
    if not trip_id:
        result.trang_thai = "KHONG_KHOP_NGAY"
        result.ghi_chu = (
            f"Khong tim thay ve ngay {ngay}. Cac ngay co ve: {_collect_trip_dates(tickets)}"
        )
        return result

    result.trip_id = trip_id
    if ticket is not None:
        route_summary = client.extract_route_summary(ticket)
        result.route_from = route_summary.get("route_from")
        result.route_to = route_summary.get("route_to")
        result.route_name = route_summary.get("route_name")
        result.departure_time = route_summary.get("departure_time")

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
        return result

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

    return result


def build_daily_report(
    client: VexereAPIClient,
    ngay: str,
    sdt: Optional[str] = None,
    route_from: Optional[str] = None,
    route_to: Optional[str] = None,
    trip_ids: Optional[set[str]] = None,
) -> list[TicketResult]:
    """Lay toan bo chuyen theo ngay de phuc vu report/extension."""
    start_date = to_api_start_date(ngay)
    tickets = client.get_tickets_for_query(
        start_date_str=start_date,
        sdt=sdt,
        route_from=route_from,
        route_to=route_to,
        trip_ids=trip_ids,
    )
    if tickets is None:
        raise RuntimeError("API 1 khong phan hoi hoac loi HTTP")

    results: list[TicketResult] = []
    for row_index, ticket in enumerate(tickets):
        trip_id = ticket.get("trip_id")
        trip_date = ticket.get("trip_date")
        if not trip_id or not trip_date:
            continue

        result = TicketResult(
            row_index=row_index,
            sdt=sdt or str(ticket.get("phone") or ""),
            ngay_van_hanh=ngay,
            trip_id=str(trip_id),
        )

        route_summary = client.extract_route_summary(ticket)
        result.route_from = route_summary.get("route_from")
        result.route_to = route_summary.get("route_to")
        result.route_name = route_summary.get("route_name")
        result.departure_time = route_summary.get("departure_time")

        detail = client.get_trip_detail(trip_id=str(trip_id), trip_date=str(trip_date))
        if detail is None:
            result.trang_thai = "LOI_API2"
            result.ghi_chu = "API 2 khong phan hoi hoac loi HTTP"
            results.append(result)
            continue

        bks, lai_xe = client.extract_bks_laixe(detail)
        result.bks = bks
        result.lai_xe = lai_xe

        if result.bks is None and result.lai_xe is None:
            if _is_unassigned_trip(detail):
                result.ghi_chu = "Trip chua gan xe/lai xe"
            else:
                result.trang_thai = "LOI_API2"
                result.ghi_chu = f"Khong tim thay field. Keys root: {list(detail.keys())}"

        results.append(result)

    LOGGER.info("Da tao %s dong report cho ngay %s", len(results), ngay)
    return results
