"""
api_client.py — Streamlit → FastAPI HTTP client (v3)
"""

import requests

BACKEND_URL = "http://127.0.0.1:8000"


def _post(endpoint: str, payload: dict) -> dict:
    resp = requests.post(f"{BACKEND_URL}{endpoint}", json=payload, timeout=30)
    if not resp.ok:
        try:
            detail = resp.json().get("detail", resp.text)
        except Exception:
            detail = resp.text
        raise Exception(detail)
    return resp.json()


def register_user(email: str, password: str,
                  display_name: str = "", phone: str = "") -> dict:
    return _post("/register", {
        "email":        email,
        "password":     password,
        "display_name": display_name,
        "phone":        phone,
    })


def verify_login(id_token: str) -> dict:
    return _post("/verify-login", {"id_token": id_token})


def save_financial_data(id_token: str, data: dict) -> dict:
    return _post("/save-financial-data", {"id_token": id_token, "data": data})


def load_financial_data(id_token: str) -> dict | None:
    result = _post("/load-financial-data", {"id_token": id_token})
    return result.get("data")


def send_alerts(id_token: str, to_number: str, to_email: str,
                sms_messages: list, voice_message: str) -> dict:
    return _post("/send-alerts", {
        "id_token":      id_token,
        "to_number":     to_number,
        "to_email":      to_email,       # new in v3
        "sms_messages":  sms_messages,
        "voice_message": voice_message,
    })
