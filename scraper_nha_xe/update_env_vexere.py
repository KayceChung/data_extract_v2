import os
from dotenv import load_dotenv

def update_env_vexere(headers: dict):
    """Update .env.vexere file with new headers."""
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env.vexere")
    lines = []
    mapping = {
        "Authorization": "VEXERE_AUTH_TOKEN",
        "Cookie": "VEXERE_COOKIE",
        "Device-Id": "VEXERE_DEVICE_ID",
        "Origin-Request-Id": "VEXERE_ORIGIN_REQUEST_ID",
        "X-Signature": "VEXERE_X_SIGNATURE",
    }
    for key, env_key in mapping.items():
        value = headers.get(key, "")
        lines.append(f"{env_key}={value}")
    with open(env_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

if __name__ == "__main__":
    # Example usage: update_env_vexere({"Authorization": "Bearer ...", ...})
    pass
