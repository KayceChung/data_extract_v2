import json
import os
from scraper_nha_xe.server import _extract_trip_row_fields

def run_test():
    path = 'scraper_nha_xe/output/ket_qua_backup.json'
    with open(path, 'r', encoding='utf-8') as f:
        payload = json.load(f)
    
    rows = payload if isinstance(payload, list) else payload.get('data', [])
    if isinstance(rows, dict): rows = rows.get('data', [])
        
    print(f"Total rows: {len(rows)}")
    for i, row in enumerate(rows[:2]):
        fields = _extract_trip_row_fields(row)
        print(f"Row {i} fields: {fields}")

if __name__ == '__main__':
    run_test()
