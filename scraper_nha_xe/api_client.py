"""Client lam viec voi API Vexere de tim trip, BKS va lai xe."""

from __future__ import annotations

import argparse
import logging
from datetime import date
import time
import unicodedata
from typing import Any, Optional

import requests

try:
    from .config import Config
    from .utils.date_utils import parse_target_date, to_trip_summary_params, trip_date_matches, trip_date_to_vn_date
except ImportError:
    from config import Config
    from utils.date_utils import parse_target_date, to_trip_summary_params, trip_date_matches, trip_date_to_vn_date


LOGGER = logging.getLogger(__name__)


def _parse_driver_names_from_team_info(team_info: str) -> list[str]:
    """Parse ten lai xe tu chuoi team_info, vd: 1~2|288690|Le Van Thao|091..."""
    names: list[str] = []
    if not team_info:
        return names

    for chunk in str(team_info).split("~"):
        parts = chunk.split("|")
        # Format thuong gap: role|driver_id|driver_name|phone
        if len(parts) >= 3:
            candidate = parts[2].strip()
            if candidate and candidate not in names:
                names.append(candidate)
        if len(names) >= 2:
            break

    return names


class VexereAPIClient:
    """Client goi API 1 va API 3 voi session tai su dung va retry."""

    def __init__(self, auth_token: Optional[str] = None, auth_cookie: Optional[dict[str, Any]] = None) -> None:
        """Khoi tao requests.Session voi token/cookie tu Config."""
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json, text/plain, */*",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            }
        )

        token_source = auth_token if auth_token is not None else Config.AUTH_TOKEN
        if token_source:
            token = token_source.strip()
            if not token.lower().startswith("bearer "):
                token = f"Bearer {token}"
            self.session.headers["Authorization"] = token

        cookie_source = auth_cookie if auth_cookie is not None else Config.AUTH_COOKIE
        if cookie_source:
            self.session.cookies.update(cookie_source)
        
        # Cache danh sach lai xe (lay 1 lan, dung nhieu lan)
        self._driver_cache: dict[int, str] = {}

    @staticmethod
    def _normalize_text(value: Any) -> str:
        """Chuan hoa chuoi de so khop khong phan biet dau va hoa thuong."""
        if value is None:
            return ""

        text = str(value).strip().lower()
        if not text:
            return ""

        normalized = unicodedata.normalize("NFKD", text)
        return "".join(ch for ch in normalized if not unicodedata.combining(ch))

    @classmethod
    def _normalize_route_filter(cls, value: Optional[str]) -> Optional[str]:
        """Tra ve None neu filter la all/rong; nguoc lai tra ve chuoi da chuan hoa."""
        normalized = cls._normalize_text(value)
        if not normalized or normalized == Config.ROUTE_ALL_VALUE:
            return None
        return normalized

    @classmethod
    def _search_string_value(cls, payload: Any, candidate_keys: tuple[str, ...]) -> Optional[str]:
        """Tim gia tri chuoi dau tien khop mot trong cac key ung vien."""
        if isinstance(payload, dict):
            for key, value in payload.items():
                key_text = cls._normalize_text(key)
                if any(candidate in key_text for candidate in candidate_keys):
                    if isinstance(value, str) and value.strip():
                        return value.strip()
                    if isinstance(value, (dict, list)):
                        nested_value = cls._search_string_value(value, candidate_keys)
                        if nested_value:
                            return nested_value

                if isinstance(value, (dict, list)):
                    nested_value = cls._search_string_value(value, candidate_keys)
                    if nested_value:
                        return nested_value

        if isinstance(payload, list):
            for item in payload:
                nested_value = cls._search_string_value(item, candidate_keys)
                if nested_value:
                    return nested_value

        return None

    @classmethod
    def _first_string_from_payloads(
        cls, payloads: tuple[Any, ...], candidate_keys: tuple[str, ...]
    ) -> Optional[str]:
        for payload in payloads:
            value = cls._search_string_value(payload, candidate_keys)
            if value:
                return value
        return None

    def extract_route_summary(
        self, ticket: dict[str, Any], trip_detail: Optional[dict[str, Any]] = None
    ) -> dict[str, Optional[str]]:
        """Rut gọn thong tin chuyen de phuc vu API/UI."""
        payloads: tuple[Any, ...] = (trip_detail, ticket) if trip_detail is not None else (ticket,)

        trip_id = ticket.get("trip_id") or ticket.get("id")
        trip_date = ticket.get("trip_date")
        route_name = self._first_string_from_payloads(
            payloads,
            (
                "route_name",
                "trip_name",
                "route",
                "line_name",
                "direction",
            ),
        )
        route_from = self._first_string_from_payloads(
            payloads,
            (
                "from_name",
                "origin_name",
                "departure_name",
                "pickup_name",
                "start_name",
                "start_point",
                "from",
            ),
        )
        route_to = self._first_string_from_payloads(
            payloads,
            (
                "to_name",
                "destination_name",
                "arrival_name",
                "dropoff_name",
                "end_name",
                "end_point",
                "to",
            ),
        )
        departure_time = self._first_string_from_payloads(
            payloads,
            (
                "departure_time",
                "depart_time",
                "start_time",
                "time",
                "departure",
            ),
        )

        if not route_name and route_from and route_to:
            route_name = f"{route_from} -> {route_to}"

        return {
            "trip_id": str(trip_id) if trip_id is not None else None,
            "trip_date": str(trip_date) if trip_date is not None else None,
            "route_from": route_from,
            "route_to": route_to,
            "route_name": route_name,
            "departure_time": departure_time,
        }

    def _ticket_matches_route(
        self, ticket: dict[str, Any], route_from: Optional[str] = None, route_to: Optional[str] = None
    ) -> bool:
        """So khop loc route theo tu/khoang den, co ho tro all."""
        from_filter = self._normalize_route_filter(route_from)
        to_filter = self._normalize_route_filter(route_to)

        if from_filter is None and to_filter is None:
            return True

        summary = self.extract_route_summary(ticket)
        haystack_from = " ".join(
            part for part in [summary.get("route_from"), summary.get("route_name")] if part
        )
        haystack_to = " ".join(
            part for part in [summary.get("route_to"), summary.get("route_name")] if part
        )

        if from_filter is not None and from_filter not in self._normalize_text(haystack_from):
            return False

        if to_filter is not None and to_filter not in self._normalize_text(haystack_to):
            return False

        return True

    def filter_tickets_by_route(
        self,
        tickets: list[dict[str, Any]],
        route_from: Optional[str] = None,
        route_to: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """Loc danh sach ve theo route, bo qua neu filter la all."""
        if self._normalize_route_filter(route_from) is None and self._normalize_route_filter(route_to) is None:
            return tickets

        return [
            ticket
            for ticket in tickets
            if self._ticket_matches_route(ticket, route_from=route_from, route_to=route_to)
        ]

    def get_tickets_by_phone(
        self, sdt: Optional[str], start_date_str: str
    ) -> Optional[list[dict[str, Any]]]:
        """Goi API 1 de lay danh sach ve theo SDT va start_date.

        Neu sdt rong, van gui request theo start_date de ho tro che do lay all.
        """
        params = {
            "comp_id": Config.COMP_ID,
            "start_date": start_date_str,
            "is_show_on_bks": 1,
        }

        if sdt:
            params["phone"] = sdt

        for attempt in range(1, Config.MAX_RETRY + 1):
            try:
                response = self.session.get(
                    Config.API_TICKET_BASE,
                    params=params,
                    timeout=Config.REQUEST_TIMEOUT,
                )
                response.raise_for_status()
                data = response.json()
                if isinstance(data, list):
                    return data

                LOGGER.warning("API 1 tra ve du lieu khong phai list: %s", type(data))
                return []
            except requests.RequestException as exc:
                wait_sec = 2 ** (attempt - 1)
                LOGGER.warning(
                    "API 1 loi lan %s/%s (SDT=%s): %s",
                    attempt,
                    Config.MAX_RETRY,
                    sdt,
                    exc,
                )
                if attempt < Config.MAX_RETRY:
                    time.sleep(wait_sec)

        return None

    def find_trip_ticket_by_date(
        self, tickets: list[dict[str, Any]], ngay_target: str
    ) -> tuple[Optional[dict[str, Any]], Optional[str], Optional[str], bool]:
        """Tim ticket/trip_id/trip_date khop ngay, hoac fallback ve co ngay gan nhat."""
        target_date = parse_target_date(ngay_target)
        nearest_match: Optional[tuple[int, date, dict[str, Any], str, str]] = None

        for ticket in tickets:
            trip_date = str(ticket.get("trip_date", ""))
            trip_id = ticket.get("trip_id")
            if trip_id and trip_date_matches(trip_date, ngay_target):
                return ticket, str(trip_id), trip_date, True

            if not trip_id or not trip_date:
                continue

            try:
                local_date = trip_date_to_vn_date(trip_date)
            except ValueError:
                continue

            distance_days = abs((local_date - target_date).days)
            candidate = (distance_days, local_date, ticket, str(trip_id), trip_date)
            if nearest_match is None or candidate[:2] < nearest_match[:2]:
                nearest_match = candidate

        if nearest_match is None:
            return None, None, None, False

        _distance_days, _local_date, ticket, trip_id, trip_date = nearest_match
        return ticket, trip_id, trip_date, False

    def find_trip_info_by_date(
        self, tickets: list[dict[str, Any]], ngay_target: str
    ) -> tuple[Optional[str], Optional[str], bool]:
        """Compat helper: tra ve trip_id/trip_date cua ve khop ngay van hanh."""
        _ticket, trip_id, trip_date, is_exact = self.find_trip_ticket_by_date(
            tickets=tickets,
            ngay_target=ngay_target,
        )
        return trip_id, trip_date, is_exact

    def get_tickets_for_query(
        self,
        start_date_str: str,
        sdt: Optional[str] = None,
        route_from: Optional[str] = None,
        route_to: Optional[str] = None,
        trip_ids: Optional[set[str]] = None,
    ) -> Optional[list[dict[str, Any]]]:
        """Lay ve theo ngay, sau do loc route local theo all/tuy chon."""
        tickets = self.get_tickets_by_phone(sdt=sdt, start_date_str=start_date_str)
        if tickets is None:
            return None

        if trip_ids:
            allowed_trip_ids = {str(trip_id).strip() for trip_id in trip_ids if str(trip_id).strip()}
            if allowed_trip_ids:
                tickets = [
                    ticket
                    for ticket in tickets
                    if str(ticket.get("trip_id") or ticket.get("id") or "").strip() in allowed_trip_ids
                ]

        return self.filter_tickets_by_route(tickets, route_from=route_from, route_to=route_to)

    def find_trip_id_by_date(self, tickets: list[dict[str, Any]], ngay_target: str) -> Optional[str]:
        """Compat helper: tra ve trip_id cua ve co ngay trip_date khop ngay van hanh."""
        trip_id, _trip_date, _is_exact = self.find_trip_info_by_date(
            tickets=tickets,
            ngay_target=ngay_target,
        )
        return trip_id

    def get_drivers(self) -> bool:
        """Goi API driver de lay danh sach lai xe va cache vao memory."""
        if self._driver_cache:
            LOGGER.info("Driver cache da co san, khong goi lai API")
            return True

        params = {"company_id": Config.COMP_ID, "type": 2}

        for attempt in range(1, Config.MAX_RETRY + 1):
            try:
                response = self.session.get(
                    Config.API_DRIVER_LIST, params=params, timeout=Config.REQUEST_TIMEOUT
                )
                response.raise_for_status()
                data = response.json()
                
                if not isinstance(data, dict):
                    LOGGER.warning("API driver tra ve du lieu khong phai dict: %s", type(data))
                    return False
                
                items = data.get("data", {}).get("items", [])
                if not items:
                    LOGGER.warning("API driver khong tra ve items")
                    return False
                
                for driver in items:
                    driver_id = driver.get("id")
                    fullname = driver.get("fullname")
                    if driver_id and fullname:
                        self._driver_cache[int(driver_id)] = str(fullname).strip()
                
                LOGGER.info("Da cache %d lai xe tu API", len(self._driver_cache))
                return True
                
            except requests.RequestException as exc:
                wait_sec = 2 ** (attempt - 1)
                LOGGER.warning("API driver loi lan %s/%s: %s", attempt, Config.MAX_RETRY, exc)
                if attempt < Config.MAX_RETRY:
                    time.sleep(wait_sec)

        return False

    def get_trip_detail(self, trip_id: str, trip_date: Optional[str] = None) -> Optional[dict[str, Any]]:
        """Goi API 3 (trip/summary) de lay chi tiet chuyen va thong tin xe/lai xe."""
        params = {
            "id": trip_id,
            "is_show_on_bks": 1,
            "mid": 1,
        }

        if trip_date:
            # API v3 can date/time theo gio Viet Nam (UTC+7)
            try:
                date_vn, time_vn = to_trip_summary_params(trip_date)
                params["date"] = date_vn
                params["time"] = time_vn
            except Exception as exc:
                LOGGER.warning("Khong parse duoc trip_date=%s: %s", trip_date, exc)

        for attempt in range(1, Config.MAX_RETRY + 1):
            try:
                response = self.session.get(
                    Config.API_TRIP_DETAIL, params=params, timeout=Config.REQUEST_TIMEOUT
                )
                response.raise_for_status()
                data = response.json()
                if isinstance(data, dict):
                    return data

                LOGGER.warning("API 3 tra ve du lieu khong phai dict: %s", type(data))
                return None
            except requests.RequestException as exc:
                wait_sec = 2 ** (attempt - 1)
                LOGGER.warning(
                    "API 3 loi lan %s/%s (trip_id=%s, trip_date=%s): %s",
                    attempt,
                    Config.MAX_RETRY,
                    trip_id,
                    trip_date,
                    exc,
                )
                if attempt < Config.MAX_RETRY:
                    time.sleep(wait_sec)

        return None

    def extract_bks_laixe(self, trip_detail: dict[str, Any]) -> tuple[Optional[str], Optional[str]]:
        """Rut trich BKS va ten lai xe tu response API 3 (trip/summary)."""
        bks: Optional[str] = None
        lai_xe: Optional[str] = None

        # Lay du lieu tu data.detail
        detail = trip_detail.get("data", {}).get("detail", {})
        if not detail:
            return None, None

        # Lay BKS tu vehicle.license_plate
        vehicle = detail.get("vehicle", {})
        if vehicle:
            bks = vehicle.get(Config.FIELD_BKS)  # license_plate
            if bks:
                bks = str(bks).strip()

        # Lay danh sach ten lai xe tu drivers array (toi da 2 ten)
        drivers = detail.get("drivers", [])
        driver_names: list[str] = []
        if isinstance(drivers, list):
            for raw_driver_id in drivers[:2]:
                if not raw_driver_id:
                    continue

                driver_id = int(raw_driver_id)
                # Tim ten lai xe tu cache
                if driver_id in self._driver_cache:
                    driver_name = self._driver_cache[driver_id]
                    if driver_name and driver_name not in driver_names:
                        driver_names.append(driver_name)
                else:
                    LOGGER.warning("Driver ID %d khong tim thay trong cache", driver_id)

        # Fallback: neu cache khong du ten, parse truc tiep tu team_info
        if len(driver_names) < 2:
            team_info = detail.get("team_info")
            if isinstance(team_info, str) and team_info:
                for name in _parse_driver_names_from_team_info(team_info):
                    if name not in driver_names:
                        driver_names.append(name)
                    if len(driver_names) >= 2:
                        break

        if driver_names:
            lai_xe = " | ".join(driver_names)

        return bks, lai_xe


def _setup_basic_logging() -> None:
    """Khoi tao logging toi thieu khi test rieng api_client.py."""
    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%H:%M:%S",
        )


def _build_cli() -> argparse.ArgumentParser:
    """Khai bao CLI de test API 1 va API 2 doc lap."""
    parser = argparse.ArgumentParser(description="Test VexereAPIClient")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("api1", help="Test API 1: lay ve theo SDT")
    p1.add_argument("--phone", required=True, help="So dien thoai da lam sach")
    p1.add_argument("--start-date", required=True, help='Dang "YYYY-mm-dd 00:00:00"')

    p2 = sub.add_parser("api2", help="Test API 2: lay chi tiet trip")
    p2.add_argument("--trip-id", required=True, help="Trip ID")

    return parser


def _main_cli() -> int:
    """Diem vao test nhanh api_client.py."""
    _setup_basic_logging()
    args = _build_cli().parse_args()

    client = VexereAPIClient()
    if args.cmd == "api1":
        tickets = client.get_tickets_by_phone(args.phone, args.start_date)
        LOGGER.info("API1 so luong ve: %s", 0 if tickets is None else len(tickets))
        if tickets:
            LOGGER.info("Ticket dau tien: %s", tickets[0])
        return 0

    if args.cmd == "api2":
        detail = client.get_trip_detail(args.trip_id)
        if not detail:
            LOGGER.error("Khong lay duoc chi tiet trip")
            return 1
        bks, laixe = client.extract_bks_laixe(detail)
        LOGGER.info("BKS=%s | Lai xe=%s", bks, laixe)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(_main_cli())
