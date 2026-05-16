"""Data models cho qua trinh xu ly ve."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Optional


@dataclass
class TicketResult:
    """Ket qua xu ly 1 dong du lieu tu Excel."""

    row_index: int
    sdt: str
    ngay_van_hanh: str
    trip_id: Optional[str] = None
    route_from: Optional[str] = None
    route_to: Optional[str] = None
    route_name: Optional[str] = None
    departure_time: Optional[str] = None
    bks: Optional[str] = None
    lai_xe: Optional[str] = None
    trang_thai: str = "OK"
    ghi_chu: Optional[str] = None

    def to_dict(self) -> dict:
        """Chuyen doi dataclass thanh dict de luu JSON."""
        return asdict(self)
