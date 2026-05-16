"""Doc/ghi du lieu Excel va backup JSON cho ket qua xu ly."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import load_workbook

try:
    from .config import Config
    from .models import TicketResult
    from .utils.date_utils import fix_date
    from .utils.sdt_utils import clean_sdt
except ImportError:
    from config import Config
    from models import TicketResult
    from utils.date_utils import fix_date
    from utils.sdt_utils import clean_sdt


def doc_excel(path: str) -> pd.DataFrame:
    """Doc Excel, validate cot bat buoc, lam sach SDT va chuan hoa ngay."""
    df = pd.read_excel(path)

    required_cols = [Config.COL_SDT, Config.COL_NGAY, Config.COL_BKS, Config.COL_LAI_XE]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Thieu cot bat buoc: {', '.join(missing_cols)}")

    # Loai bo dong khong co SDT hoac ngay van hanh
    df = df.dropna(subset=[Config.COL_SDT, Config.COL_NGAY]).copy()

    df[Config.COL_SDT] = df[Config.COL_SDT].apply(clean_sdt)
    df[Config.COL_NGAY] = df[Config.COL_NGAY].apply(lambda x: fix_date(str(x)))

    # Loai bo tiep cac dong sau khi clean bi rong
    df = df[(df[Config.COL_SDT].str.len() > 0) & (df[Config.COL_NGAY].str.len() > 0)]
    return df


def ghi_ket_qua_vao_excel(path: str, results: list[TicketResult]) -> None:
    """Ghi BKS va lai xe vao file goc bang openpyxl de giu format."""
    wb = load_workbook(path)
    ws = wb.active

    header_map: dict[str, int] = {}
    for col in range(1, ws.max_column + 1):
        val = ws.cell(row=1, column=col).value
        if isinstance(val, str):
            header_map[val.strip()] = col

    for required in [Config.COL_BKS, Config.COL_LAI_XE]:
        if required not in header_map:
            raise ValueError(f"Khong tim thay cot {required} trong header Excel")

    col_bks = header_map[Config.COL_BKS]
    col_lai_xe = header_map[Config.COL_LAI_XE]

    for item in results:
        if item.trang_thai != "OK":
            continue

        excel_row = item.row_index + 2
        ws.cell(row=excel_row, column=col_bks, value=item.bks)
        ws.cell(row=excel_row, column=col_lai_xe, value=item.lai_xe)

    wb.save(path)


def luu_json_backup(results: list[TicketResult], path: str) -> None:
    """Luu backup JSON ket qua vao output voi UTF-8."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    data: list[dict[str, Any]] = [r.to_dict() for r in results]
    out_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
