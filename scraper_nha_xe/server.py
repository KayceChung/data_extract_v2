"""Local API server cho Chrome extension va automation."""

from __future__ import annotations

import logging
import os
import unicodedata
from datetime import datetime, timedelta
from http.cookies import SimpleCookie
from typing import Any, Dict, Optional, List
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import requests
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

try:
    from .api_client import VexereAPIClient
    from .config import Config
    from .report_service import build_daily_report
except ImportError:
    from api_client import VexereAPIClient
    from config import Config
    from report_service import build_daily_report

GET_TRIPS_FIELDS = (
    "Id,Name,Info,SeatTemplateInfo,FareInfo,StatusInfo,BaseId,Type,Time,Alias,TeamInfo,"
    "VehicleInfo,FromArea,ToArea,Note,RouteInfo,SeatSummaryInfo,TotalSeats,ClosedStatus,"
    "PassengerMoney,ProductMoney,FeeMoney,BranchReceiveProduct,RealDepartureTime,"
    "PickedPointsInfo,TransferPointsInfo,NewFare,DisplayOrder,Description,TotalBookedSeats,"
    "TotalPaidSeats,Deposit,ContractNumber,ExtraNote,SeatTemplateName,TotalValidSeats,"
    "IsContractedBus,SeatTemplateId,PassengerProductMoney,PickupPassengerNumber,"
    "PickupPassengerMoney,PassengerPreOrderNumber,PassengerPreOrderMoney,UsingSpecialLayout,"
    "IsEnhanced,VehicleId,FirstDriverId,SecondDriverId,ThirdDriverId,"
    "FirstAssistantId,SecondAssistantId,ThirdAssistantId,Code,DefaultTeamInfo,"
    "UsePhoneNumberWhenAssign,IsCustomerTrip,IsCommodityTrip,ContractedBusMoney,RevenuesInfo,"
    "SeatPolicyInfo,IsPrgUpdatedDate,IsPrgHistoryInfo,BusinessType,DefaultTripMetadata,"
    "ArrivalTime,OfficialTime"
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
app = FastAPI(title="scraper_nha_xe", version="1.0.0")
LOGGER = logging.getLogger(__name__)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_API_KEY = os.environ.get("API_KEY", "")


def _check_api_key(x_api_key: str = Header(default="")) -> None:
    """Xac thuc API key neu duoc cau hinh qua bien moi truong API_KEY."""
    if _API_KEY and x_api_key != _API_KEY:
        raise HTTPException(status_code=401, detail="API key khong hop le.")


class ReportRequest(BaseModel):
    """Payload gui tu extension hoac client HTTP."""

    ngay: str = Field(..., description="Ngay van hanh theo dang dd/mm/yyyy")
    sdt: Optional[str] = Field(default=None, description="SDT neu muon loc theo nguoi gui ve")
    route_from: Optional[str] = Field(default=None, description="Diem di, hoac all")
    route_to: Optional[str] = Field(default=None, description="Diem den, hoac all")
    auth_token: Optional[str] = Field(default=None, description="Authorization token lay tu Network")
    auth_cookie: Optional[Dict[str, Any]] = Field(default=None, description="Cookie dict neu can")
    context_url: Optional[str] = Field(default=None, description="URL get_trips bat tu page de lay trip_id")
    headers: Dict[str, str] = Field(default_factory=dict, description="Headers bat duoc tu page")


class TripRawRequest(BaseModel):
    """Payload cho endpoint proxy get_trips RAW."""

    url: str = Field(..., description="URL get_trips day du query params")
    headers: Dict[str, str] = Field(default_factory=dict, description="Header map bat tu request tren page")


class TripSummaryRawRequest(BaseModel):
    """Payload cho endpoint proxy trip/summary RAW."""

    trip_id: str = Field(..., description="Trip ID")
    date: str = Field(..., description="Ngay theo dang yyyy-mm-dd")
    time: str = Field(..., description="Gio theo dang HH:MM")
    auth_token: Optional[str] = Field(default=None, description="Authorization token")
    headers: Dict[str, str] = Field(default_factory=dict, description="Headers bat duoc tu page")


class TripSummaryRangeRequest(BaseModel):
    """Payload lay tom tat chuyen theo khoang ngay."""

    from_date: str = Field(..., description="Ngay bat dau, ho tro dd/mm/yyyy hoac yyyy-mm-dd")
    to_date: str = Field(..., description="Ngay ket thuc, ho tro dd/mm/yyyy hoac yyyy-mm-dd")
    route_from: Optional[str] = Field(default=None, description="Diem di, hoac all")
    route_to: Optional[str] = Field(default=None, description="Diem den, hoac all")
    route_from_id: Optional[int] = Field(default=None, description="ID diem di")
    route_to_id: Optional[int] = Field(default=None, description="ID diem den")
    route_id: Optional[int] = Field(default=None, description="ID route tu company routes")
    route_name_exact: Optional[str] = Field(default=None, description="Ten tuyen can khop chinh xac")
    auth_token: Optional[str] = Field(default=None, description="Authorization token")
    context_url: Optional[str] = Field(default=None, description="URL get_trips da bat tu page de lay trip_id[]")
    headers: Dict[str, str] = Field(default_factory=dict, description="Headers bat duoc tu page")


class RoutesRawRequest(BaseModel):
    """Payload cho endpoint proxy company routes RAW."""

    auth_token: Optional[str] = Field(default=None, description="Authorization token")
    context_url: Optional[str] = Field(default=None, description="URL get_trips de fallback lay route")
    headers: Dict[str, str] = Field(default_factory=dict, description="Header map bat tu request tren page")


class CapturedTripItem(BaseModel):
    """Mau trip da capture tu extension."""

    ngay: Optional[str] = Field(default="", description="Ngay theo dang dd/mm/yyyy")
    trip_id: str = Field(..., description="Trip ID")
    tuyen: Optional[str] = Field(default="", description="Ten tuyen")
    tu: Optional[str] = Field(default="", description="Diem di")
    den: Optional[str] = Field(default="", description="Diem den")
    gio_xuat_ben: Optional[str] = Field(default="", description="Gio xuat ben")
    tai_xe_1: Optional[str] = Field(default="", description="Tai xe 1")
    tai_xe_2: Optional[str] = Field(default="", description="Tai xe 2")
    bks: Optional[str] = Field(default="", description="BKS")
    note: Optional[str] = Field(default="", description="Ghi chu")


class CapturedTripsRequest(BaseModel):
    """Payload nhan du lieu trip capture tu extension."""

    items: List[CapturedTripItem] = Field(default_factory=list, description="Danh sach trip capture")
    capture_date: Optional[str] = Field(default=None, description="Ngay capture")
    source: Optional[str] = Field(default="extension", description="Nguon du lieu")


def _parse_date_input(value: str) -> datetime:
    text = (value or "").strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError(f"Ngay khong hop le: {value}")


def _cookie_header_to_dict(cookie_header: str) -> Dict[str, str]:
    if not cookie_header:
        return {}

    parsed = SimpleCookie()
    parsed.load(cookie_header)
    return {key: morsel.value for key, morsel in parsed.items()}


def _split_driver_names(lai_xe: Optional[str]) -> tuple[Optional[str], Optional[str]]:
    if not lai_xe:
        return None, None
    parts = [part.strip() for part in lai_xe.split("|") if part.strip()]
    if not parts:
        return None, None
    driver_1 = parts[0] if len(parts) >= 1 else None
    driver_2 = parts[1] if len(parts) >= 2 else None
    return driver_1, driver_2


def _extract_driver_names_from_team_info(team_info: Any) -> tuple[Optional[str], Optional[str]]:
    if not team_info:
        return None, None

    names: list[str] = []
    for chunk in str(team_info).split("~"):
        parts = chunk.split("|")
        if len(parts) >= 3:
            name = parts[2].strip()
            if name and name not in names:
                names.append(name)
        if len(names) >= 2:
            break

    if not names:
        return None, None
    return names[0], names[1] if len(names) > 1 else None


def _extract_area_name(area_info: Any) -> Optional[str]:
    if area_info is None:
        return None
    text = str(area_info).strip()
    if not text:
        return None
    parts = text.split("|")
    if len(parts) >= 4:
        return parts[3].strip() or None
    return text


def _extract_area_id(area_info: Any) -> Optional[int]:
    if area_info is None:
        return None

    if isinstance(area_info, dict):
        for key in ("id", "area_id", "areaId"):
            value = area_info.get(key)
            if value is None:
                continue
            try:
                return int(str(value).strip())
            except ValueError:
                continue
        return None

    text = str(area_info).strip()
    if not text:
        return None

    parts = text.split("|")
    if not parts:
        return None

    try:
        return int(parts[0].strip())
    except ValueError:
        return None


def _extract_license_plate(vehicle_info: Any) -> Optional[str]:
    if vehicle_info is None:
        return None

    if isinstance(vehicle_info, dict):
        plate = vehicle_info.get("license_plate")
        return str(plate).strip() if plate else None

    text = str(vehicle_info).strip()
    if not text:
        return None

    parts = [part.strip() for part in text.split("|") if part.strip()]
    for part in parts:
        if "-" in part and any(char.isdigit() for char in part):
            return part

    if len(parts) >= 2:
        return parts[1]
    return parts[0] if parts else None


def _extract_trip_row_fields(row: Any) -> Optional[Dict[str, Any]]:
    """Normalize get_trips row from either list-based or dict-based payload."""
    if isinstance(row, list):
        if len(row) < 14:
            return None

        return {
            "trip_id": str(row[0]).strip() if row[0] is not None else "",
            "route_name": str(row[1]).strip() if row[1] is not None else None,
            "fare_info": row[4] if len(row) > 4 else None,
            "departure_time": str(row[8]).strip() if len(row) > 8 and row[8] is not None else None,
            "team_info": row[10] if len(row) > 10 else None,
            "vehicle_info": row[11] if len(row) > 11 else None,
            "from_area": row[12] if len(row) > 12 else None,
            "to_area": row[13] if len(row) > 13 else None,
            "note": str(row[14]).strip() if len(row) > 14 and row[14] is not None else None,
        }

    if isinstance(row, dict):
        trip_id = row.get("Id") or row.get("id") or row.get("trip_id")
        route_name = row.get("Name") or row.get("name") or row.get("RouteName")
        departure_time = row.get("Time") or row.get("departure_time")
        fare_info = row.get("FareInfo") or row.get("fare_info")
        team_info = row.get("TeamInfo") or row.get("team_info")
        vehicle_info = row.get("VehicleInfo") or row.get("vehicle_info")
        from_area = row.get("FromArea") or row.get("from_area")
        to_area = row.get("ToArea") or row.get("to_area")
        note = row.get("Note") or row.get("note") or row.get("ExtraNote")

        return {
            "trip_id": str(trip_id).strip() if trip_id is not None else "",
            "route_name": str(route_name).strip() if route_name is not None else None,
            "fare_info": fare_info,
            "departure_time": str(departure_time).strip() if departure_time is not None else None,
            "team_info": team_info,
            "vehicle_info": vehicle_info,
            "from_area": from_area,
            "to_area": to_area,
            "note": str(note).strip() if note is not None else None,
        }

    return None


def _extract_get_trips_query_context(context_url: Optional[str]) -> Dict[str, Any]:
    default_context: Dict[str, Any] = {
        "comp_id": Config.COMP_ID,
        "type": None,
        "fields": GET_TRIPS_FIELDS,
        "is_show_on_bks": "1",
        "mid": None,
        "trip_ids": [],
    }

    if not context_url:
        return default_context

    parsed = urlparse(context_url)
    query = parse_qs(parsed.query)

    fields = (query.get("fields") or [default_context["fields"]])[0]
    normalized_fields = ",".join(
        [
            field.strip()
            for field in str(fields).split(",")
            if field.strip() and "REMOVED" not in field.upper()
        ]
    ) or default_context["fields"]

    return {
        "comp_id": (query.get("comp_id") or [default_context["comp_id"]])[0],
        "type": (query.get("type") or [default_context["type"]])[0],
        "fields": normalized_fields,
        "is_show_on_bks": (query.get("is_show_on_bks") or [default_context["is_show_on_bks"]])[0],
        "mid": (query.get("mid") or [default_context["mid"]])[0],
        "trip_ids": [trip_id for trip_id in (query.get("trip_id[]") or []) if trip_id],
    }


def _sanitize_forward_headers(headers: Dict[str, str]) -> Dict[str, str]:
    """Loai bo header khong hop le khi forward bang requests."""
    blocked = {"host", "connection", "content-length", "if-none-match"}
    cleaned: Dict[str, str] = {}

    for key, value in headers.items():
        if not key or value is None:
            continue
        key_text = str(key).strip()
        if not key_text:
            continue
        if key_text.startswith(":"):
            continue
        if key_text.lower() in blocked:
            continue
        cleaned[key_text] = str(value)

    return cleaned


def _deep_find_list(payload: Any) -> list[Any]:
    if isinstance(payload, list):
        return payload

    if not isinstance(payload, dict):
        return []

    for key in ("items", "routes", "data", "result"):
        value = payload.get(key)
        if isinstance(value, list):
            return value

    for value in payload.values():
        found = _deep_find_list(value)
        if found:
            return found

    return []


def _build_route_items_from_get_trips_rows(rows: list[Any]) -> list[Dict[str, Any]]:
    seen: set[tuple[Optional[int], Optional[int], str]] = set()
    route_items: list[Dict[str, Any]] = []

    for row in rows:
        normalized = _extract_trip_row_fields(row)
        if not normalized:
            continue

        from_area = normalized.get("from_area")
        to_area = normalized.get("to_area")
        route_name = str(normalized.get("route_name") or "").strip()

        from_id = _extract_area_id(from_area)
        to_id = _extract_area_id(to_area)
        from_name = _extract_area_name(from_area)
        to_name = _extract_area_name(to_area)

        if not route_name:
            route_name = " - ".join([part for part in [from_name, to_name] if part])

        key = (from_id, to_id, route_name)
        if key in seen:
            continue
        seen.add(key)

        route_items.append(
            {
                "id": None,
                "route_id": None,
                "name": route_name or None,
                "from_id": from_id,
                "to_id": to_id,
                "from_name": from_name,
                "to_name": to_name,
                "source": "get_trips",
            }
        )

    return route_items


def _date_param_to_ddmmyyyy(date_text: Optional[str]) -> str:
    raw = (date_text or "").strip()
    if not raw:
        return datetime.now().strftime("%d/%m/%Y")

    # get_trips often uses dd-mm-yyyy in query.
    if len(raw) == 10 and raw[2] == "-" and raw[5] == "-":
        return f"{raw[0:2]}/{raw[3:5]}/{raw[6:10]}"

    if len(raw) == 10 and raw[4] == "-" and raw[7] == "-":
        return f"{raw[8:10]}/{raw[5:7]}/{raw[0:4]}"

    return raw


def _normalize_route_filter(value: Optional[str]) -> Optional[str]:
    text = (value or "").strip().lower()
    if not text or text == Config.ROUTE_ALL_VALUE:
        return None

    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    if not text:
        return ""
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _route_matches_filters(
    route_from_text: Optional[str],
    route_to_text: Optional[str],
    route_name_text: Optional[str],
    route_from_id_value: Optional[int],
    route_to_id_value: Optional[int],
    route_id_value: Optional[int],
    from_filter: Optional[str],
    to_filter: Optional[str],
    from_id_filter: Optional[int],
    to_id_filter: Optional[int],
    route_id_filter: Optional[int],
) -> bool:
    id_match = True
    if route_id_filter is not None and route_id_value is not None and route_id_filter != route_id_value:
        id_match = False
    if from_id_filter is not None and route_from_id_value is not None and from_id_filter != route_from_id_value:
        id_match = False
    if to_id_filter is not None and route_to_id_value is not None and to_id_filter != route_to_id_value:
        id_match = False

    # If user selected IDs and row has no IDs, treat as unknown instead of hard-fail.
    if from_id_filter is not None and route_from_id_value is None:
        id_match = False
    if to_id_filter is not None and route_to_id_value is None:
        id_match = False

    if from_filter is None and to_filter is None:
        return id_match

    from_haystack = _normalize_text(" ".join([part for part in [route_from_text, route_name_text] if part]))
    to_haystack = _normalize_text(" ".join([part for part in [route_to_text, route_name_text] if part]))

    text_match = True
    if from_filter is not None and from_filter not in from_haystack:
        text_match = False
    if to_filter is not None and to_filter not in to_haystack:
        text_match = False

    # Prefer matching by text when available to avoid false negatives from mismatched IDs
    # between routes API and get_trips payload.
    return text_match or id_match


def _normalize_context_url(context_url: Optional[str]) -> Optional[str]:
    text = (context_url or "").strip()
    if not text:
        return None

    parsed = urlparse(text)
    if parsed.scheme and parsed.netloc:
        return text

    if text.startswith("/"):
        return f"https://nhaxe.vexere.com{text}"

    return f"https://nhaxe.vexere.com/{text}"


def _fare_info_has_segment(fare_info: Any, from_id_filter: Optional[int], to_id_filter: Optional[int]) -> bool:
    if from_id_filter is None or to_id_filter is None:
        return False
    if fare_info is None:
        return False

    text = str(fare_info)
    if not text.strip():
        return False

    for chunk in text.split("~"):
        segment = chunk.strip()
        if not segment:
            continue

        parts = segment.split("|")
        if len(parts) < 2:
            continue

        from_raw = parts[0].strip()
        to_raw = parts[1].strip()

        # First segment may start with a prefix like "1~178508"
        if "~" in from_raw:
            from_raw = from_raw.split("~")[-1].strip()

        try:
            from_value = int(from_raw)
            to_value = int(to_raw)
        except ValueError:
            continue

        if from_value == from_id_filter and to_value == to_id_filter:
            return True

    return False


def _extract_trip_rows(payload_json: Any) -> list[Any]:
    """Trich xuat danh sach row tu response get_trips.

    Ho tro 2 dang:
      - {"data": {"data": [...]}}   (nested)
      - {"data": [...]}             (flat list)
    """
    if isinstance(payload_json, list):
        return payload_json
    if not isinstance(payload_json, dict):
        return []
    data_value = payload_json.get("data")
    if isinstance(data_value, list):
        return data_value
    if isinstance(data_value, dict):
        inner = data_value.get("data")
        if isinstance(inner, list):
            return inner
    return []


def _fetch_get_trips_rows_by_date(
    context_url: Optional[str],
    ngay_ddmmyyyy: str,
    headers: Dict[str, str],
    diagnostics: Optional[Dict[str, Any]] = None,
) -> list[Any]:

    try:
        target_date = _parse_date_input(ngay_ddmmyyyy)
    except ValueError as exc:
        LOGGER.error(f"[get_trips_rows_by_date] Invalid date input: {ngay_ddmmyyyy} | Error: {exc}")
        return []

    normalized_context_url = _normalize_context_url(context_url)

    if normalized_context_url:
        LOGGER.info(f"[get_trips_rows_by_date] context_url: {normalized_context_url}")
        parsed = urlparse(normalized_context_url)
        if parsed.scheme and parsed.netloc:
            query_pairs = parse_qs(parsed.query, keep_blank_values=True)
            context_date_str = (query_pairs.get("date") or [""])[0]
            try:
                context_date = datetime.strptime(context_date_str, "%d-%m-%Y")
            except ValueError:
                context_date = None

            same_date = context_date is not None and context_date.date() == target_date.date()

            if same_date:
                # Dung nguyen xi URL da bat - X-Signature van con hieu luc
                request_url = normalized_context_url
                request_headers = headers
                LOGGER.info(f"[get_trips_rows_by_date] Same date – using context_url verbatim")
            else:
                # Ngay khac: doi date, xoa trip_id[] (cu the theo trang), xoa X-Signature (se sai)
                query_pairs["date"] = [target_date.strftime("%d-%m-%Y")]
                query_pairs.pop("trip_id[]", None)
                query_pairs.pop("trip_id", None)
                # Xoa fields co REMOVED
                fields_values = query_pairs.get("fields") or []
                if fields_values:
                    cleaned_fields = ",".join(
                        f.strip()
                        for f in str(fields_values[0]).split(",")
                        if f.strip() and "REMOVED" not in f.upper()
                    )
                    if cleaned_fields:
                        query_pairs["fields"] = [cleaned_fields]
                request_url = urlunparse(
                    (
                        parsed.scheme,
                        parsed.netloc,
                        parsed.path,
                        parsed.params,
                        urlencode(query_pairs, doseq=True),
                        parsed.fragment,
                    )
                )
                request_headers = {k: v for k, v in headers.items() if k.lower() != "x-signature"}
                LOGGER.info(f"[get_trips_rows_by_date] Different date – rebuilt URL, removed X-Signature")

            try:
                LOGGER.info(f"[get_trips_rows_by_date] Requesting: {request_url}")
                response = requests.get(request_url, headers=request_headers, timeout=30)
                if diagnostics is not None:
                    diagnostics["request_url"] = request_url
                    diagnostics["status_code"] = response.status_code
                response.raise_for_status()
                payload_json = response.json()
                rows = _extract_trip_rows(payload_json)
                if isinstance(rows, list) and rows:
                    if diagnostics is not None:
                        diagnostics["rows"] = len(rows)
                    return rows
                if diagnostics is not None:
                    diagnostics["rows"] = 0
                    diagnostics["error"] = "empty_rows"
            except requests.RequestException as exc:
                LOGGER.error(f"[get_trips_rows_by_date] RequestException: {exc}")
                if diagnostics is not None:
                    diagnostics["error"] = str(exc)
                    response = getattr(exc, "response", None)
                    if response is not None:
                        diagnostics["status_code"] = response.status_code
                        diagnostics["response_snippet"] = response.text[:300]
            except ValueError as exc:
                LOGGER.error(f"[get_trips_rows_by_date] ValueError (JSON?): {exc}")
                if diagnostics is not None:
                    diagnostics["error"] = f"json_error: {exc}"

    default_url = (
        "https://nhaxe.vexere.com/api/v1/trip/get_trips"
        f"?comp_id={Config.COMP_ID}"
        f"&fields={urlencode({'fields': GET_TRIPS_FIELDS})[7:]}"
        f"&date={target_date.strftime('%d-%m-%Y')}"
        "&is_show_on_bks=1"
    )


    try:
        LOGGER.info(f"[get_trips_rows_by_date] Fallback default_url: {default_url} | headers: {headers}")
        response = requests.get(default_url, headers=headers, timeout=30)
        if diagnostics is not None:
            diagnostics["request_url"] = default_url
            diagnostics["status_code"] = response.status_code
        response.raise_for_status()
        payload_json = response.json()
    except requests.RequestException as exc:
        LOGGER.error(f"[get_trips_rows_by_date] Fallback RequestException: {exc}")
        if diagnostics is not None:
            diagnostics["error"] = str(exc)
            response = getattr(exc, "response", None)
            if response is not None:
                diagnostics["status_code"] = response.status_code
                diagnostics["response_snippet"] = response.text[:300]
        return []
    except ValueError as exc:
        LOGGER.error(f"[get_trips_rows_by_date] Fallback ValueError (JSON?): {exc}")
        if diagnostics is not None:
            diagnostics["error"] = f"json_error: {exc}"
        return []

    rows = _extract_trip_rows(payload_json)
    if diagnostics is not None:
        diagnostics["rows"] = len(rows) if isinstance(rows, list) else 0
        if not rows:
            diagnostics["error"] = diagnostics.get("error") or "empty_rows"
    return rows if isinstance(rows, list) else []


def _collect_trip_ids_for_route(
    context_url: Optional[str],
    ngay_ddmmyyyy: str,
    headers: Dict[str, str],
    route_from: Optional[str],
    route_to: Optional[str],
    route_from_id: Optional[int],
    route_to_id: Optional[int],
    route_id: Optional[int],
) -> Optional[set[str]]:
    from_filter = _normalize_route_filter(route_from)
    to_filter = _normalize_route_filter(route_to)

    if (
        from_filter is None
        and to_filter is None
        and route_from_id is None
        and route_to_id is None
        and route_id is None
    ):
        return None
    if not context_url:
        return None

    rows = _fetch_get_trips_rows_by_date(context_url=context_url, ngay_ddmmyyyy=ngay_ddmmyyyy, headers=headers)
    if not rows:
        return None

    matched_trip_ids: set[str] = set()
    for row in rows:
        normalized = _extract_trip_row_fields(row)
        if not normalized:
            continue

        trip_id = normalized.get("trip_id") or ""
        if not trip_id:
            continue

        route_name = normalized.get("route_name")
        fare_info = normalized.get("fare_info")
        from_area = normalized.get("from_area")
        to_area = normalized.get("to_area")
        route_from_id_value = _extract_area_id(from_area)
        route_to_id_value = _extract_area_id(to_area)
        route_id_value = None
        if isinstance(row, dict):
            for key in ("route_id", "routeId", "RouteId"):
                value = row.get(key)
                if value is None:
                    continue
                try:
                    route_id_value = int(str(value).strip())
                    break
                except ValueError:
                    continue

        tu = _extract_area_name(from_area)
        den = _extract_area_name(to_area)

        segment_match = _fare_info_has_segment(fare_info, route_from_id, route_to_id)

        if _route_matches_filters(
            route_from_text=tu,
            route_to_text=den,
            route_name_text=route_name,
            route_from_id_value=route_from_id_value,
            route_to_id_value=route_to_id_value,
            route_id_value=route_id_value,
            from_filter=from_filter,
            to_filter=to_filter,
            from_id_filter=route_from_id,
            to_id_filter=route_to_id,
            route_id_filter=route_id,
        ) or segment_match:
            matched_trip_ids.add(trip_id)

    return matched_trip_ids


@app.get("/health")
def health() -> Dict[str, str]:
    """Kiem tra server da san sang."""
    return {"status": "ok"}


@app.post("/report")
def report(payload: ReportRequest, _: None = Depends(_check_api_key)) -> Dict[str, Any]:
    """Tra ve toan bo chuyen theo ngay de phuc vu cham cong."""
    try:
        safe_headers = _sanitize_forward_headers(payload.headers)
        trip_ids = _collect_trip_ids_for_route(
            context_url=payload.context_url,
            ngay_ddmmyyyy=payload.ngay,
            headers=safe_headers,
            route_from=payload.route_from,
            route_to=payload.route_to,
            route_from_id=None,
            route_to_id=None,
            route_id=None,
        )

        if trip_ids is not None and not trip_ids:
            return {
                "count": 0,
                "items": [],
                "config": {
                    "route_all_value": Config.ROUTE_ALL_VALUE,
                    "trip_id_optimized": True,
                },
            }

        client = VexereAPIClient(auth_token=payload.auth_token, auth_cookie=payload.auth_cookie)
        results = build_daily_report(
            client=client,
            ngay=payload.ngay,
            sdt=payload.sdt,
            route_from=payload.route_from,
            route_to=payload.route_to,
            trip_ids=trip_ids,
        )
        return {
            "count": len(results),
            "items": [item.to_dict() for item in results],
            "config": {
                "route_all_value": Config.ROUTE_ALL_VALUE,
                "trip_id_optimized": trip_ids is not None,
            },
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        LOGGER.exception("Report API bi loi: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/trip-raw")
def trip_raw(payload: TripRawRequest, _: None = Depends(_check_api_key)) -> Dict[str, Any]:
    """Replay request get_trips voi URL + headers bat tu extension."""
    url = payload.url.strip()

    if url.startswith("/"):
        url = f"https://nhaxe.vexere.com{url}"

    if "/api/v1/trip/get_trips" not in url:
        raise HTTPException(status_code=400, detail="URL khong phai endpoint get_trips")

    safe_headers = _sanitize_forward_headers(payload.headers)

    try:
        response = requests.get(url, headers=safe_headers, timeout=30)
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Khong goi duoc get_trips: {exc}") from exc

    try:
        data: Any = response.json()
    except ValueError:
        data = {
            "raw_text": response.text,
        }

    return {
        "status_code": response.status_code,
        "ok": response.ok,
        "url": response.url,
        "data": data,
    }


@app.post("/trip-summary-raw")
def trip_summary_raw(payload: TripSummaryRawRequest, _: None = Depends(_check_api_key)) -> Dict[str, Any]:
    """Goi truc tiep API v3 trip/summary voi trip_id/date/time."""
    url = "https://nhaxe.vexere.com/api/v3/trip/summary"

    safe_headers = _sanitize_forward_headers(payload.headers)
    safe_headers.setdefault("Accept", "application/json, text/plain, */*")
    safe_headers.setdefault("Referer", "https://nhaxe.vexere.com/")
    safe_headers.setdefault("X-Requested-With", "XMLHttpRequest")

    token = (payload.auth_token or "").strip()
    if token:
        if not token.lower().startswith("bearer "):
            token = f"Bearer {token}"
        safe_headers["Authorization"] = token

    params = {
        "id": payload.trip_id.strip(),
        "date": payload.date.strip(),
        "time": payload.time.strip(),
        "is_show_on_bks": 1,
        "mid": 1,
    }

    if not params["id"] or not params["date"] or not params["time"]:
        raise HTTPException(status_code=400, detail="Thieu trip_id/date/time")

    try:
        response = requests.get(url, headers=safe_headers, params=params, timeout=30)
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Khong goi duoc trip/summary: {exc}") from exc

    try:
        data: Any = response.json()
    except ValueError:
        data = {
            "raw_text": response.text,
        }

    return {
        "status_code": response.status_code,
        "ok": response.ok,
        "url": response.url,
        "data": data,
    }


@app.post("/trip-summary-range")
def trip_summary_range(payload: TripSummaryRangeRequest, _: None = Depends(_check_api_key)) -> Dict[str, Any]:
    """Lay tat ca chuyen trong khoang ngay va tra ve tom tat tuyen/tai xe/BKS."""

    try:
        from_dt = _parse_date_input(payload.from_date)
        to_dt = _parse_date_input(payload.to_date)
    except ValueError as exc:
        LOGGER.error(f"[trip_summary_range] Invalid date input: from_date={payload.from_date}, to_date={payload.to_date} | Error: {exc}")
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if from_dt > to_dt:
        LOGGER.error(f"[trip_summary_range] from_date > to_date: from_date={payload.from_date}, to_date={payload.to_date}")
        raise HTTPException(status_code=400, detail="from_date phai <= to_date")

    safe_headers = _sanitize_forward_headers(payload.headers)
    safe_headers.setdefault("Accept", "*/*")
    safe_headers.setdefault("Referer", "https://nhaxe.vexere.com/")
    safe_headers.setdefault("X-Requested-With", "XMLHttpRequest")

    token = (
        (payload.auth_token or "").strip()
        or safe_headers.get("Authorization")
        or safe_headers.get("authorization")
    )
    if token:
        if not token.lower().startswith("bearer "):
            token = f"Bearer {token}"
        safe_headers["Authorization"] = token

    cookie_header = safe_headers.get("Cookie") or safe_headers.get("cookie") or ""
    cookie_dict = _cookie_header_to_dict(cookie_header)
    if cookie_dict and "Cookie" not in safe_headers and "cookie" not in safe_headers:
        safe_headers["Cookie"] = cookie_header

    # Log input parameters for debugging
    LOGGER.info(
        "[trip_summary_range] from_date=%s, to_date=%s, route_from=%s, route_to=%s, "
        "route_from_id=%s, route_to_id=%s, route_id=%s, context_url=%s, headers=%s",
        payload.from_date,
        payload.to_date,
        payload.route_from,
        payload.route_to,
        payload.route_from_id,
        payload.route_to_id,
        payload.route_id,
        payload.context_url,
        safe_headers,
    )

    items: list[Dict[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()
    day = from_dt
    from_filter = _normalize_route_filter(getattr(payload, "route_from", None))
    to_filter = _normalize_route_filter(getattr(payload, "route_to", None))
    from_id_filter = getattr(payload, "route_from_id", None)
    to_id_filter = getattr(payload, "route_to_id", None)
    route_id_filter = getattr(payload, "route_id", None)
    exact_route_name_filter = _normalize_text(getattr(payload, "route_name_exact", None))
    if not exact_route_name_filter:
        exact_route_name_filter = ""
    if route_id_filter is not None:
        try:
            route_id_filter = int(route_id_filter)
        except (TypeError, ValueError):
            route_id_filter = None
    if route_id_filter is not None and route_id_filter <= 0:
        route_id_filter = None
    debug_days: list[Dict[str, Any]] = []

    while day <= to_dt:
        ngay_ddmmyyyy = day.strftime("%d/%m/%Y")
        day_debug: Dict[str, Any] = {"date": ngay_ddmmyyyy}
        rows = _fetch_get_trips_rows_by_date(
            context_url=payload.context_url,
            ngay_ddmmyyyy=ngay_ddmmyyyy,
            headers=safe_headers,
            diagnostics=day_debug,
        )
        day_debug["fetched_rows"] = len(rows)
        day_debug["matched_rows"] = 0
        if not rows:
            debug_days.append(day_debug)
            day += timedelta(days=1)
            continue

        for row in rows:
            normalized = _extract_trip_row_fields(row)
            if not normalized:
                continue

            trip_id = normalized.get("trip_id") or ""
            if not trip_id:
                continue

            key = (ngay_ddmmyyyy, trip_id)
            if key in seen_keys:
                continue
            seen_keys.add(key)

            route_name = normalized.get("route_name")
            fare_info = normalized.get("fare_info")
            team_info = normalized.get("team_info")
            vehicle_info = normalized.get("vehicle_info")
            from_area = normalized.get("from_area")
            to_area = normalized.get("to_area")
            departure_time = normalized.get("departure_time")
            route_id_value = None
            if isinstance(row, dict):
                for key in ("route_id", "routeId", "RouteId"):
                    value = row.get(key)
                    if value is None:
                        continue
                    try:
                        route_id_value = int(str(value).strip())
                        break
                    except ValueError:
                        continue

            tu = _extract_area_name(from_area)
            den = _extract_area_name(to_area)
            route_name_for_exact = route_name or " - ".join([part for part in [tu, den] if part])
            if exact_route_name_filter and _normalize_text(route_name_for_exact) != exact_route_name_filter:
                continue
            route_from_id_value = _extract_area_id(from_area)
            route_to_id_value = _extract_area_id(to_area)
            driver_1, driver_2 = _extract_driver_names_from_team_info(team_info)
            bks = _extract_license_plate(vehicle_info)

            segment_match = _fare_info_has_segment(fare_info, from_id_filter, to_id_filter)

            if not (
                _route_matches_filters(
                route_from_text=tu,
                route_to_text=den,
                route_name_text=route_name,
                route_from_id_value=route_from_id_value,
                route_to_id_value=route_to_id_value,
                route_id_value=route_id_value,
                from_filter=from_filter,
                to_filter=to_filter,
                from_id_filter=from_id_filter,
                to_id_filter=to_id_filter,
                route_id_filter=route_id_filter,
                )
                or segment_match
            ):
                continue

            tuyen = route_name or ""
            if not tuyen:
                tuyen = " - ".join([part for part in [tu, den] if part])

            note_value = normalized.get("note")

            items.append(
                {
                    "ngay": ngay_ddmmyyyy,
                    "trip_id": trip_id,
                    "tuyen": tuyen or None,
                    "tu": tu,
                    "den": den,
                    "tu_id": route_from_id_value,
                    "den_id": route_to_id_value,
                    "route_id": route_id_value,
                    "gio_xuat_ben": departure_time,
                    "tai_xe_1": driver_1,
                    "tai_xe_2": driver_2,
                    "bks": bks,
                    "note": note_value,
                }
            )
            day_debug["matched_rows"] += 1

        debug_days.append(day_debug)

        day += timedelta(days=1)

    return {
        "count": len(items),
        "from_date": from_dt.strftime("%d/%m/%Y"),
        "to_date": to_dt.strftime("%d/%m/%Y"),
        "items": items,
        "debug": {
            "context_url": _normalize_context_url(payload.context_url),
            "has_authorization": bool(
                safe_headers.get("Authorization") or safe_headers.get("authorization")
            ),
            "days": debug_days,
        },
    }


@app.post("/routes-raw")
def routes_raw(payload: RoutesRawRequest, _: None = Depends(_check_api_key)) -> Dict[str, Any]:
    """Goi truc tiep API v3 company routes de lay toan bo chang dang khai thac."""
    safe_headers = _sanitize_forward_headers(payload.headers)
    safe_headers.setdefault("Accept", "application/json, text/plain, */*")
    safe_headers.setdefault("Referer", "https://nhaxe.vexere.com/")
    safe_headers.setdefault("X-Requested-With", "XMLHttpRequest")

    token = (
        (payload.auth_token or "").strip()
        or safe_headers.get("Authorization")
        or safe_headers.get("authorization")
    )
    if token:
        if not token.lower().startswith("bearer "):
            token = f"Bearer {token}"
        safe_headers["Authorization"] = token

    if "Authorization" not in safe_headers and "authorization" not in safe_headers:
        raise HTTPException(status_code=400, detail="Thieu Authorization token")

    route_urls = [
        (
            "company_v3",
            f"https://nhaxe.vexere.com/api/v3/company/{Config.COMP_ID}/routes",
        ),
        (
            "trip_get_routes_v1",
            f"https://nhaxe.vexere.com/api/v1/trip/get_routes?comp_id={Config.COMP_ID}",
        ),
    ]

    diagnostics: list[Dict[str, Any]] = []
    for source, url in route_urls:
        LOGGER.info("[routes_raw] Trying source=%s url=%s", source, url)
        try:
            response = requests.get(url, headers=safe_headers, timeout=30)
        except requests.RequestException as exc:
            LOGGER.error("[routes_raw] source=%s RequestException: %s", source, exc)
            diagnostics.append({"source": source, "url": url, "error": str(exc)})
            continue

        LOGGER.info("[routes_raw] source=%s status=%s ok=%s", source, response.status_code, response.ok)
        try:
            data: Any = response.json()
        except ValueError:
            LOGGER.warning("[routes_raw] source=%s non-JSON body: %.200s", source, response.text)
            data = {"raw_text": response.text}

        route_items = _deep_find_list(data)
        LOGGER.info("[routes_raw] source=%s found_routes=%s", source, len(route_items) if isinstance(route_items, list) else 0)
        diagnostics.append(
            {
                "source": source,
                "url": response.url,
                "status_code": response.status_code,
                "ok": response.ok,
                "found_routes": len(route_items) if isinstance(route_items, list) else 0,
            }
        )

        if response.ok and isinstance(route_items, list) and route_items:
            return {
                "status_code": response.status_code,
                "ok": True,
                "url": response.url,
                "source": source,
                "data": data,
            }

    # Fallback: derive route list from get_trips rows in captured context.
    context_url = _normalize_context_url(payload.context_url)
    if context_url:
        parsed = urlparse(context_url)
        query = parse_qs(parsed.query)
        context_date = _date_param_to_ddmmyyyy((query.get("date") or [""])[0])
        diag: Dict[str, Any] = {}
        rows = _fetch_get_trips_rows_by_date(
            context_url=context_url,
            ngay_ddmmyyyy=context_date,
            headers=safe_headers,
            diagnostics=diag,
        )
        route_items = _build_route_items_from_get_trips_rows(rows)
        diagnostics.append(
            {
                "source": "get_trips_context",
                "context_date": context_date,
                "fetched_rows": len(rows),
                "found_routes": len(route_items),
                "get_trips_diag": diag,
            }
        )
        if route_items:
            return {
                "status_code": 200,
                "ok": True,
                "url": context_url,
                "source": "get_trips_context",
                "data": {
                    "message": "Success (fallback from get_trips)",
                    "items": route_items,
                },
                "diagnostics": diagnostics,
            }

    raise HTTPException(
        status_code=502,
        detail={
            "message": "Khong tai duoc danh sach tuyen tu API",
            "diagnostics": diagnostics,
        },
    )


@app.post("/captured-trips")
def process_captured_trips(payload: CapturedTripsRequest, _: None = Depends(_check_api_key)) -> Dict[str, Any]:
    """Nhan va xu ly du lieu trip capture tu Chrome extension.
    
    Input: Items capture tu extension
    Output: Formatted items san sang de push len Google Sheets
    """
    if not payload.items:
        return {
            "status": "ok",
            "count": 0,
            "items": [],
            "message": "No items to process",
        }

    processed_items: list[Dict[str, Any]] = []
    
    for item in payload.items:
        # Validate trip_id
        trip_id = (item.trip_id or "").strip()
        if not trip_id:
            continue
        
        # Prepare row data
        row_item = {
            "id": trip_id,  # Google Sheets column 0
            "ngay": (item.ngay or "").strip() or (payload.capture_date or ""),
            "trip_id": trip_id,
            "tuyen": (item.tuyen or "").strip(),
            "tu": (item.tu or "").strip(),
            "den": (item.den or "").strip(),
            "gio_xuat_ben": (item.gio_xuat_ben or "").strip(),
            "tai_xe": (item.tai_xe_1 or "").strip(),
            "bks": (item.bks or "").strip(),
            "cap_nhat_luc": datetime.now().isoformat(),
            "ghi_chu": (item.note or "").strip(),
            "loai_luot": "",  # Will be determined by sheet side
            "tai_xe_2": (item.tai_xe_2 or "").strip(),
        }
        
        # Add row for first driver
        if row_item["tai_xe"]:
            row_data = [
                row_item["id"],
                row_item["ngay"],
                row_item["trip_id"],
                row_item["tuyen"],
                row_item["tu"],
                row_item["den"],
                row_item["gio_xuat_ben"],
                row_item["tai_xe"],
                row_item["bks"],
                row_item["cap_nhat_luc"],
                row_item["ghi_chu"],
                row_item["loai_luot"],
            ]
            processed_items.append(row_data)
        
        # Add second row if second driver exists (same trip_id)
        if row_item["tai_xe_2"]:
            row_data = [
                row_item["id"],
                row_item["ngay"],
                row_item["trip_id"],
                row_item["tuyen"],
                row_item["tu"],
                row_item["den"],
                row_item["gio_xuat_ben"],
                row_item["tai_xe_2"],
                row_item["bks"],
                row_item["cap_nhat_luc"],
                row_item["ghi_chu"],
                row_item["loai_luot"],
            ]
            processed_items.append(row_data)
        
        # If no drivers but has trip, add one row
        if not row_item["tai_xe"] and not row_item["tai_xe_2"]:
            row_data = [
                row_item["id"],
                row_item["ngay"],
                row_item["trip_id"],
                row_item["tuyen"],
                row_item["tu"],
                row_item["den"],
                row_item["gio_xuat_ben"],
                "",
                row_item["bks"],
                row_item["cap_nhat_luc"],
                row_item["ghi_chu"],
                row_item["loai_luot"],
            ]
            processed_items.append(row_data)
    
    return {
        "status": "ok",
        "count": len(processed_items),
        "items": processed_items,
        "capture_date": payload.capture_date,
        "source": payload.source,
        "message": f"Processed {len(processed_items)} rows from {len(payload.items)} items",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "server:app",
        host=Config.LOCAL_API_HOST,
        port=Config.LOCAL_API_PORT,
        reload=False,
    )
