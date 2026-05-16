@echo off
cd /d "b:\Thảo Nhi Test #4"
"b:\Thảo Nhi Test #4\.venv\Scripts\python.exe" -m uvicorn scraper_nha_xe.server:app --port 8000 --log-level info >> "b:\Thảo Nhi Test #4\server.log" 2>&1
