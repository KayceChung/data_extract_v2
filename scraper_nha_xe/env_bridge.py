
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import os
from pathlib import Path

app = FastAPI()

# CORS middleware cho phép extension truy cập API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["chrome-extension://gijkbeppfflodinhbjiaakjkeoollbbk", "http://localhost", "http://127.0.0.1", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

WORKSPACE_DIR = Path(__file__).parent.parent
ENV_PATH = WORKSPACE_DIR / ".env.vexere"

@app.post("/update_env_vexere")
async def update_env_vexere(request: Request):
    data = await request.json()
    mapping = {
        "Authorization": "VEXERE_AUTH_TOKEN",
        "Cookie": "VEXERE_COOKIE",
        "Device-Id": "VEXERE_DEVICE_ID",
        "Origin-Request-Id": "VEXERE_ORIGIN_REQUEST_ID",
        "X-Signature": "VEXERE_X_SIGNATURE",
    }
    lines = []
    for key, env_key in mapping.items():
        value = data.get(key, "")
        lines.append(f"{env_key}={value}")
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return JSONResponse({"status": "ok", "message": f"Updated {ENV_PATH}"})

@app.get("/ping")
def ping():
    return {"status": "ok"}
