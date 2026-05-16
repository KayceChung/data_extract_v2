import json
import os
from scraper_nha_xe.server import (
    _extract_trip_row_fields,
    _route_matches_filters,
    _fare_info_has_segment
)

def find_json():
    # Candidates for fixture
    candidates = [
        'get_trip.json',
        'scraper_nha_xe/output/ket_qua_backup.json',
        'get_trips_error.json'
    ]
    for path in candidates:
        if os.path.exists(path) and os.path.getsize(path) > 0:
            return path
    return None

def run_test():
    path = find_json()
    if not path:
        print("No valid JSON fixture found.")
        return
        
    print(f"Using fixture: {path}")
    with open(path, 'r', encoding='utf-8') as f:
        payload = json.load(f)
    
    # Check for different possible structures
    if 'data' in payload and isinstance(payload['data'], dict) and 'data' in payload['data']:
        rows = payload['data']['data']
    elif 'data' in payload and isinstance(payload['data'], list):
        rows = payload['data']
    else:
        rows = []
        
    start_area_id = 178500
    end_area_id = 182713
    route_id_filter = 26973575
    
    matched_trips = []
    
    for row in rows:
        fields = _extract_trip_row_fields(row)
        trip_id = fields.get('trip_id')
        fare_info = fields.get('fare_info', {})
        
        route_match = _route_matches_filters(row, start_area_id, end_area_id, route_id_filter)
        segment_match = _fare_info_has_segment(fare_info, start_area_id, end_area_id)
        
        if route_match or segment_match:
            matched_trips.append(trip_id)
            
    print(f"matched_count: {len(matched_trips)}")
    print(f"first_3_ids: {matched_trips[:3]}")

if __name__ == '__main__':
    run_test()
