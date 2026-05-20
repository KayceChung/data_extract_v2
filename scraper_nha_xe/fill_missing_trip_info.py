import requests
import json
import os
from scraper_nha_xe.get_vexere_headers import get_vexere_headers
from typing import List, Dict

def fetch_trip_summary(trip_id: str) -> dict:
    url = f"https://nhaxe.vexere.com/api/v3/trip/summary?trip_id={trip_id}"
    headers = get_vexere_headers()
    resp = requests.get(url, headers=headers, timeout=20)
    if resp.status_code == 200:
        return resp.json()
    return {}

def fill_missing_info(trips: List[Dict]) -> List[Dict]:
    updated = []
    for trip in trips:
        missing = not trip.get("tai_xe_1") and not trip.get("tai_xe_2") or not trip.get("bks")
        if missing and trip.get("trip_id"):
            detail = fetch_trip_summary(trip["trip_id"])
            team = detail.get("TeamInfo") or detail.get("teamInfo")
            vehicle = detail.get("VehicleInfo") or detail.get("vehicleInfo")
            # Parse driver names
            if team:
                names = [chunk.split("|")[2].strip() for chunk in str(team).split("~") if "|" in chunk and len(chunk.split("|"))>=3]
                trip["tai_xe_1"] = names[0] if len(names) > 0 else ""
                trip["tai_xe_2"] = names[1] if len(names) > 1 else ""
            # Parse license plate
            if vehicle:
                if isinstance(vehicle, dict):
                    trip["bks"] = vehicle.get("license_plate") or vehicle.get("licensePlate") or ""
                else:
                    trip["bks"] = str(vehicle)
        updated.append(trip)
    return updated

def main():
    # Đọc danh sách trips từ file (hoặc thay bằng nguồn của bạn)
    with open("trips_missing_info.json", "r", encoding="utf-8") as f:
        trips = json.load(f)
    filled = fill_missing_info(trips)
    with open("trips_filled.json", "w", encoding="utf-8") as f:
        json.dump(filled, f, ensure_ascii=False, indent=2)
    print("Đã cập nhật thông tin tài xế/bks cho các trip thiếu!")

if __name__ == "__main__":
    main()
