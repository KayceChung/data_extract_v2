import requests
import json
from scraper_nha_xe.get_vexere_headers import get_vexere_headers

def fetch_trip_summary(trip_id):
    url = f"https://nhaxe.vexere.com/api/v3/trip/summary?trip_id={trip_id}"
    headers = get_vexere_headers()
    resp = requests.get(url, headers=headers, timeout=20)
    if resp.status_code == 200:
        return resp.json()
    return {}

def enrich_all_trips(trip_ids):
    enriched = []
    for trip_id in trip_ids:
        detail = fetch_trip_summary(trip_id)
        if not detail:
            continue
        # Chuẩn hóa dữ liệu
        team = detail.get("TeamInfo") or detail.get("teamInfo")
        vehicle = detail.get("VehicleInfo") or detail.get("vehicleInfo")
        note = detail.get("Note") or detail.get("note") or ""
        departure_time = detail.get("Time") or detail.get("departure_time") or ""
        # Parse driver names
        driver1, driver2 = "", ""
        if team:
            names = [chunk.split("|")[2].strip() for chunk in str(team).split("~") if "|" in chunk and len(chunk.split("|"))>=3]
            driver1 = names[0] if len(names) > 0 else ""
            driver2 = names[1] if len(names) > 1 else ""
        # Parse license plate
        bks = ""
        if vehicle:
            if isinstance(vehicle, dict):
                bks = vehicle.get("license_plate") or vehicle.get("licensePlate") or ""
            else:
                bks = str(vehicle)
        enriched.append({
            "trip_id": trip_id,
            "gio_xuat_ben": departure_time,
            "tai_xe_1": driver1,
            "tai_xe_2": driver2,
            "bks": bks,
            "note": note,
            # ...bổ sung các trường khác nếu cần...
        })
    return enriched

def main():
    with open("trip_ids.json", "r", encoding="utf-8") as f:
        trip_ids = json.load(f)
    full_info = enrich_all_trips(trip_ids)
    with open("trips_full_info.json", "w", encoding="utf-8") as f:
        json.dump(full_info, f, ensure_ascii=False, indent=2)
    print("Đã lấy đầy đủ thông tin cho tất cả trip_id!")

if __name__ == "__main__":
    main()
