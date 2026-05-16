import requests
import json

url = "https://nhaxe.vexere.com/api/v1/vehicle?filter%5Bwhere%5D%5Bcomp_id%5D=46249&filter%5Bper_page%5D=100000"
headers = {
    "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0eXAiOjEsImlkIjoxNDU3OTAsInVzciI6Imh2bWFpaG9hLmhrb3QiLCJhZ3QiOjQ2MzIxLCJjcG4iOjQ2MjQ5LCJpc192eHJfYWNjb3VudCI6ZmFsc2UsInByZCI6bnVsbCwiZXhwIjoxNzc4ODMzODIzfQ.OEl8NeIAn3Eu8InxjbBRFxNogVzqDV2eTi-OszdwsFg"
}

response = requests.get(url, headers=headers)
response.raise_for_status()

with open("vehicle_filter.json", "w", encoding="utf-8") as f:
    json.dump(response.json(), f, ensure_ascii=False, indent=2)

print("Đã lưu kết quả vào vehicle_filter.json")