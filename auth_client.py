"""
auth_client.py — Firebase Auth via REST API (no JS SDK needed)
Used by Streamlit to login and get an ID token.
"""

import requests
import os

FIREBASE_API_KEY = os.getenv("FIREBASE_WEB_API_KEY", "AIzaSyCrFqR9Kyv8b1Yzbhaix6FPUItdGVWLnNk")
SIGNIN_URL  = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FIREBASE_API_KEY}"


def firebase_login(email: str, password: str) -> dict:
    """
    Authenticate with Firebase and return id_token + user info.
    Returns: {"id_token": ..., "email": ..., "uid": ...}
    Raises: ValueError on bad credentials
    """
    resp = requests.post(SIGNIN_URL, json={
        "email": email,
        "password": password,
        "returnSecureToken": True,
    }, timeout=10)

    body = resp.json()

    if "error" in body:
        msg = body["error"].get("message", "Login failed")
        raise ValueError(_friendly_error(msg))

    return {
        "id_token":    body["idToken"],
        "email":       body["email"],
        "uid":         body["localId"],
        "display_name": body.get("displayName", ""),
    }


def _friendly_error(code: str) -> str:
    return {
        "EMAIL_NOT_FOUND":       "No account found with that email.",
        "INVALID_PASSWORD":      "Incorrect password.",
        "USER_DISABLED":         "This account has been disabled.",
        "INVALID_LOGIN_CREDENTIALS": "Invalid email or password.",
    }.get(code, f"Login error: {code}")
