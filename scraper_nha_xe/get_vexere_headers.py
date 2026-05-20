import os
import json
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env.vexere"))

def get_vexere_headers():
    headers = {}
    token = os.getenv("VEXERE_AUTH_TOKEN", "").strip()
    cookie = os.getenv("VEXERE_COOKIE", "").strip()
    device_id = os.getenv("VEXERE_DEVICE_ID", "").strip()
    origin_request_id = os.getenv("VEXERE_ORIGIN_REQUEST_ID", "").strip()
    x_signature = os.getenv("VEXERE_X_SIGNATURE", "").strip()
    if token:
        headers["Authorization"] = token
    if cookie:
        headers["Cookie"] = cookie
    if device_id:
        headers["Device-Id"] = device_id
    if origin_request_id:
        headers["Origin-Request-Id"] = origin_request_id
    if x_signature:
        headers["X-Signature"] = x_signature
    return headers

if __name__ == "__main__":
    print(json.dumps(get_vexere_headers(), ensure_ascii=False, indent=2))
