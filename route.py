import requests
import json
from uvicorn import run

url = "https://nhaxe.vexere.com/api/v3/company/46249/routes"
headers = {
    "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0eXAiOjEsImlkIjoxNDU3OTAsInVzciI6Imh2bWFpaG9hLmhrb3QiLCJhZ3QiOjQ2MzIxLCJjcG4iOjQ2MjQ5LCJpc192eHJfYWNjb3VudCI6ZmFsc2UsInByZCI6bnVsbCwiZXhwIjoxNzc4ODMzODIzfQ.OEl8NeIAn3Eu8InxjbBRFxNogVzqDV2eTi-OszdwsFg"
}

res = requests.get(url, headers=headers)
res.raise_for_status()
with open("route.json", "w", encoding="utf-8") as f:
    json.dump(res.json(), f, ensure_ascii=False, indent=2)

run("app:app", host="0.0.0.0", port=8000)