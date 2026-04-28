# FDIS — Real-Time System Setup Guide

## Folder Structure

```
fdis_project/
│
├── app.py                  ← Streamlit frontend (auth + original logic)
├── auth_client.py          ← Firebase REST login helper
├── api_client.py           ← HTTP client → FastAPI backend
│
├── src/                    ← Your existing modules (unchanged)
│   ├── financial_calculator.py
│   ├── risk_model.py
│   └── decision_engine.py
│
└── backend/
    ├── main.py             ← FastAPI app (auth, Firestore, Twilio)
    ├── requirements.txt    ← Backend dependencies
    ├── .env.example        ← Rename to .env and fill in credentials
    └── serviceAccountKey.json  ← Your Firebase service account JSON (YOU ADD THIS)
```

---

## Step 1 — Firebase Setup

1. Go to [Firebase Console](https://console.firebase.google.com)
2. Open your project → Project Settings → Service Accounts
3. Click **Generate new private key** → save as `backend/serviceAccountKey.json`
4. Go to **Authentication** → Sign-in Method → Enable **Email/Password**
5. Go to Project Settings → General → copy your **Web API Key**
6. Open `auth_client.py` → replace `YOUR_FIREBASE_WEB_API_KEY` with it
   (or set env var: `FIREBASE_WEB_API_KEY=your_key`)

---

## Step 2 — Twilio Setup

1. Log in to [Twilio Console](https://console.twilio.com)
2. Copy your **Account SID** and **Auth Token**
3. Copy your **Twilio phone number** (format: `+1XXXXXXXXXX`)
4. In `backend/`, copy `.env.example` to `.env` and fill in values:

```
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_FROM_NUMBER=+1XXXXXXXXXX
```

---

## Step 3 — Install Dependencies

### Backend
```bash
cd backend
pip install -r requirements.txt
```

### Frontend (if not already installed)
```bash
pip install streamlit requests
```

---

## Step 4 — Run the System

Open **two terminals**:

### Terminal 1 — Start FastAPI backend
```bash
cd backend
uvicorn main:app --reload --port 8000
```

### Terminal 2 — Start Streamlit frontend
```bash
# from the fdis_project root
streamlit run app.py
```

Visit: http://localhost:8501

---

## How It Works (Integration Flow)

```
User opens app.py
      │
      ▼
[Login / Register screen]
  Login → auth_client.py → Firebase REST API → gets id_token
  Register → api_client.py → FastAPI /register → Firebase Auth creates user
      │
      ▼
[Authenticated — financial dashboard shown]
  User fills sidebar → clicks Analyze
      │
      ▼
  api_client.py → POST /save-financial-data → Firestore stores under uid
      │
      ▼
  User clicks "Send SMS + Voice Alerts" (if fluctuation detected)
      │
      ▼
  api_client.py → POST /send-alerts → FastAPI → Twilio sends SMS + calls
```

---

## Environment Variables Quick Reference

| Variable               | Where to set         | Value |
|------------------------|----------------------|-------|
| `FIREBASE_WEB_API_KEY` | `auth_client.py` or env | From Firebase console |
| `TWILIO_ACCOUNT_SID`   | `backend/.env`       | From Twilio console |
| `TWILIO_AUTH_TOKEN`    | `backend/.env`       | From Twilio console |
| `TWILIO_FROM_NUMBER`   | `backend/.env`       | Your Twilio number |

---

## Notes

- Financial logic (`src/` folder) is **100% untouched**
- Session persists via `st.session_state` — refreshing page requires re-login
- Firestore saves the latest financial snapshot under: `users/{uid}/financial_data/latest`
- Voice alerts use Twilio TTS (Alice voice, en-IN) — no audio file needed
