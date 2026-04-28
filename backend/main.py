"""
FDIS Backend — FastAPI v3.0
New in this version (added on top of v2.0 — nothing removed):
  - WhatsApp TEXT alert via Twilio WhatsApp sandbox
  - WhatsApp VOICE NOTE (gTTS mp3 → Firebase Storage → Twilio media_url)
  - Email alert via Gmail SMTP + App Password
  - AlertRequest schema extended: to_email field added
  - /send-alerts now calls all 5 channels: SMS x3, voice call, WhatsApp
    text, WhatsApp voice note, email
  - Credentials: ALL secrets via os.getenv() only — never hardcoded

SECURITY NOTE:
  Your previous file had hardcoded Twilio credentials on lines 48-50.
  Regenerate your Twilio Auth Token at console.twilio.com immediately,
  then put ALL credentials in backend/.env (never in source code).

ONE-TIME SETUP (read before running):
  1. pip install twilio gtts firebase-admin fastapi uvicorn python-dotenv
  2. Twilio WhatsApp Sandbox:
       console.twilio.com → Messaging → Try it out → Send a WhatsApp message
       User must send "join <sandbox-word>" to +14155238886 once.
  3. Gmail App Password:
       myaccount.google.com → Security → 2-Step Verification → App Passwords
       Generate one for "Mail" — use it as GMAIL_APP_PASSWORD in .env
  4. Firebase Storage bucket must exist (created automatically when you
       enable Storage in Firebase Console).
  5. .env file (place next to main.py):
       TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
       TWILIO_AUTH_TOKEN=your_new_token_after_regenerating
       TWILIO_FROM_NUMBER=+16414006086
       TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
       GMAIL_SENDER=your_gmail@gmail.com
       GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
       FIREBASE_STORAGE_BUCKET=your-project-id.appspot.com

Run with: uvicorn main:app --reload --port 8000
"""

# ── Standard library ──────────────────────────────────────────────
import os, re, logging, html, smtplib, tempfile
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any, List

# ── Third-party ───────────────────────────────────────────────────
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

import firebase_admin
from firebase_admin import credentials, auth, firestore, storage

from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse
from twilio.base.exceptions import TwilioRestException

from gtts import gTTS

# ── Load .env ─────────────────────────────────────────────────────
load_dotenv()   # reads backend/.env into os.environ

# ── Logging ───────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("fdis")

# ── FastAPI app ───────────────────────────────────────────────────
app = FastAPI(title="FDIS Backend", version="3.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Firebase ──────────────────────────────────────────────────────
FIREBASE_STORAGE_BUCKET = os.getenv("FIREBASE_STORAGE_BUCKET", "")

cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred, {
    "storageBucket": FIREBASE_STORAGE_BUCKET
})
db = firestore.client()

# ── Twilio ────────────────────────────────────────────────────────
TWILIO_SID           = os.getenv("TWILIO_ACCOUNT_SID",   "")
TWILIO_AUTH_TOKEN    = os.getenv("TWILIO_AUTH_TOKEN",     "")
TWILIO_FROM_NUM      = os.getenv("TWILIO_FROM_NUMBER",    "")   # E.164 for SMS + calls
TWILIO_WA_FROM       = os.getenv("TWILIO_WHATSAPP_FROM",  "whatsapp:+14155238886")  # sandbox default

if not all([TWILIO_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUM]):
    log.warning("Twilio credentials missing — set them in backend/.env")

TWILIO_CLIENT = Client(TWILIO_SID, TWILIO_AUTH_TOKEN)

# ── Gmail ─────────────────────────────────────────────────────────
GMAIL_SENDER       = os.getenv("GMAIL_SENDER",       "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")

if not all([GMAIL_SENDER, GMAIL_APP_PASSWORD]):
    log.warning("Gmail credentials missing — email alerts will fail.")


# ════════════════════════════════════════════════════════════════
# Pydantic schemas
# ════════════════════════════════════════════════════════════════

class RegisterRequest(BaseModel):
    email: str
    password: str
    display_name: Optional[str] = ""
    phone: Optional[str] = ""

class LoginRequest(BaseModel):
    id_token: str

class FinancialDataRequest(BaseModel):
    id_token: str
    data: Dict[str, Any]

class AlertRequest(BaseModel):
    id_token: str
    to_number: str        # E.164 phone, e.g. "+919876543210"
    to_email: str         # user's email for email alert
    sms_messages: List[str]
    voice_message: str    # used for both voice call and WhatsApp voice note


# ════════════════════════════════════════════════════════════════
# Helper — token verification
# ════════════════════════════════════════════════════════════════

def verify_token(id_token: str) -> str:
    try:
        decoded = auth.verify_id_token(id_token)
        return decoded["uid"]
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


# ════════════════════════════════════════════════════════════════
# Helper — phone normalisation (unchanged from v2)
# ════════════════════════════════════════════════════════════════

def normalize_phone(number: str) -> str:
    """
    Converts any reasonably formatted Indian number to E.164.
    Accepts: 9876543210 / 09876543210 / +919876543210
    """
    cleaned = re.sub(r"[\s\-\(\)]", "", number.strip())
    if cleaned.startswith("+"):
        if len(cleaned) < 8 or len(cleaned) > 16:
            raise ValueError(f"Phone number length looks wrong: {cleaned}")
        return cleaned
    if re.match(r"^[6-9]\d{9}$", cleaned):
        return "+91" + cleaned
    if re.match(r"^0[6-9]\d{9}$", cleaned):
        return "+91" + cleaned[1:]
    raise ValueError(
        f"Cannot parse '{number}'. Use international format: +919876543210"
    )


# ════════════════════════════════════════════════════════════════
# Helper — emoji stripping for SMS (unchanged from v2)
# ════════════════════════════════════════════════════════════════

def strip_emoji(text: str) -> str:
    replacements = {
        "📊": "[FDIS Alert]", "⚠️": "[Warning]",  "⚠":  "[Warning]",
        "🚨": "[Critical]",  "📱": "[SMS]",        "✅": "[OK]",
        "❌": "[Error]",      "🔊": "[Voice]",      "📈": "[Spike]",
        "📉": "[Drop]",       "💰": "[Savings]",    "🎉": "[Congrats]",
    }
    for emoji, replacement in replacements.items():
        text = text.replace(emoji, replacement)
    return text


# ════════════════════════════════════════════════════════════════
# Helper — TwiML builder for voice call (unchanged from v2)
# ════════════════════════════════════════════════════════════════

def build_twiml(message: str) -> str:
    """
    Uses the Twilio SDK to produce valid TwiML — never raw f-strings.
    html.escape() prevents XML-injection from ₹ symbols, &, < etc.
    """
    if not message or not message.strip():
        message = "This is an FDIS financial alert. Please log in to view your report."

    safe_message = html.escape(message)

    response = VoiceResponse()
    response.say(safe_message, voice="alice", language="en-IN")
    response.pause(length=1)
    response.say("End of FDIS alert.", voice="alice", language="en-IN")

    twiml_str = str(response)
    log.info(f"TwiML built: {twiml_str[:120]}...")
    return twiml_str


# ════════════════════════════════════════════════════════════════
# NEW Helper — WhatsApp TEXT via Twilio
# ════════════════════════════════════════════════════════════════

def send_whatsapp_text(to_number: str, message: str) -> dict:
    """
    Sends a WhatsApp text message using Twilio's WhatsApp sandbox.

    IMPORTANT — the user must have sent "join <sandbox-word>" to
    +14155238886 on WhatsApp at least once before this will work.
    Sandbox keyword is shown in: Twilio Console → Messaging → Try it out
    → Send a WhatsApp message.

    to_number : E.164 format, e.g. "+919876543210"
    message   : plain text (emoji OK for WhatsApp, unlike SMS)
    """
    wa_to = f"whatsapp:{to_number}"
    msg = TWILIO_CLIENT.messages.create(
        from_=TWILIO_WA_FROM,
        body=message,
        to=wa_to,
    )
    log.info(f"WhatsApp text sent — SID={msg.sid} status={msg.status} to={wa_to}")
    return {"sid": msg.sid, "status": msg.status}


# ════════════════════════════════════════════════════════════════
# NEW Helper — WhatsApp VOICE NOTE via gTTS + Firebase Storage
# ════════════════════════════════════════════════════════════════

def send_whatsapp_voice(to_number: str, message: str) -> dict:
    """
    Converts the alert message to an mp3 using gTTS (Google Text-to-Speech),
    uploads it to Firebase Storage with a public URL, then sends it as a
    WhatsApp media message (voice note) via Twilio.

    Why Firebase Storage:
      Twilio must fetch the audio file from a public HTTPS URL — it cannot
      read local files. Firebase Storage provides a permanent signed URL
      that Twilio can reach.

    Flow:
      message → gTTS → alert.mp3 (temp file)
              → Firebase Storage (fdis-alerts/alert_<uid>.mp3)
              → public download URL
              → Twilio messages.create(media_url=[url])
    """
    if not message or not message.strip():
        message = "FDIS financial alert. Please check your account."

    # ── Step 1: Convert text → mp3 ───────────────────────────────
    # Use a temp file so concurrent requests don't overwrite each other
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        tmp_path = tmp.name

    tts = gTTS(text=message, lang="en", tld="co.in")   # Indian English accent
    tts.save(tmp_path)
    log.info(f"gTTS mp3 saved to {tmp_path}")

    # ── Step 2: Upload to Firebase Storage ───────────────────────
    bucket = storage.bucket()   # uses FIREBASE_STORAGE_BUCKET set at init
    # Use a unique filename per upload to avoid caching issues
    import time
    blob_name = f"fdis-alerts/alert_{int(time.time())}.mp3"
    blob = bucket.blob(blob_name)
    blob.upload_from_filename(tmp_path, content_type="audio/mpeg")

    # Make the file publicly readable
    blob.make_public()
    public_url = blob.public_url
    log.info(f"mp3 uploaded to Firebase Storage: {public_url}")

    # Clean up temp file
    os.remove(tmp_path)

    # ── Step 3: Send via Twilio WhatsApp ─────────────────────────
    wa_to = f"whatsapp:{to_number}"
    msg = TWILIO_CLIENT.messages.create(
        from_=TWILIO_WA_FROM,
        media_url=[public_url],
        to=wa_to,
    )
    log.info(f"WhatsApp voice note sent — SID={msg.sid} to={wa_to}")
    return {"sid": msg.sid, "status": msg.status, "audio_url": public_url}


# ════════════════════════════════════════════════════════════════
# NEW Helper — Email alert via Gmail SMTP
# ════════════════════════════════════════════════════════════════

def send_email_alert(to_email: str, subject: str, body: str) -> dict:
    """
    Sends an HTML-formatted email via Gmail SMTP using an App Password.

    Setup:
      1. Enable 2-Step Verification on your Google account.
      2. Go to myaccount.google.com → Security → App Passwords.
      3. Create one for "Mail" / "Other".
      4. Use that 16-character password as GMAIL_APP_PASSWORD in .env.
         (Your normal Gmail password will NOT work — Gmail blocks it.)

    Why App Password instead of OAuth:
      OAuth requires a web redirect flow that doesn't work cleanly inside
      a backend-only FastAPI app. App Passwords are the correct simple
      solution for server-side email sending.
    """
    if not GMAIL_SENDER or not GMAIL_APP_PASSWORD:
        raise RuntimeError("Gmail credentials not configured in .env")

    # Build a clean HTML email
    html_body = f"""
    <html><body style="font-family:sans-serif;max-width:600px;margin:auto;padding:20px;">
      <div style="background:linear-gradient(135deg,#4f7df3,#7c5cfc);
                  padding:20px 28px;border-radius:12px 12px 0 0;">
        <h2 style="color:white;margin:0;font-size:1.3rem;letter-spacing:.05em;">
          📈 FDIS Financial Alert
        </h2>
        <p style="color:rgba(255,255,255,.8);margin:6px 0 0;font-size:.85rem;">
          Financial Decision Intelligence System
        </p>
      </div>
      <div style="background:#f8faff;border:1.5px solid #dde5f8;border-top:none;
                  border-radius:0 0 12px 12px;padding:24px 28px;">
        <p style="color:#1a2035;font-size:.95rem;line-height:1.7;white-space:pre-wrap;">{body}</p>
        <hr style="border:none;border-top:1.5px solid #e0e8f8;margin:20px 0;">
        <p style="color:#9aaac5;font-size:.75rem;margin:0;">
          This alert was generated by FDIS v3.0 &nbsp;·&nbsp;
          CIP Project — SCSVMVDU Faculty of Engineering &amp; Technology
        </p>
      </div>
    </body></html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = f"FDIS Alerts <{GMAIL_SENDER}>"
    msg["To"]      = to_email
    msg.attach(MIMEText(body, "plain"))         # plain fallback
    msg.attach(MIMEText(html_body, "html"))     # HTML version

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.ehlo()
        server.starttls()
        server.login(GMAIL_SENDER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_SENDER, to_email, msg.as_string())

    log.info(f"Email sent to {to_email}")
    return {"status": "sent", "to": to_email}


# ════════════════════════════════════════════════════════════════
# Routes — unchanged from v2
# ════════════════════════════════════════════════════════════════

@app.get("/")
def root():
    return {"status": "FDIS backend v3.0 running"}


@app.post("/register")
def register(req: RegisterRequest):
    try:
        user = auth.create_user(
            email=req.email,
            password=req.password,
            display_name=req.display_name,
        )
        db.collection("users").document(user.uid).set({
            "email":        req.email,
            "display_name": req.display_name,
            "phone":        req.phone or "",
            "created_at":   firestore.SERVER_TIMESTAMP,
        })
        log.info(f"Registered new user: {req.email} (uid={user.uid})")
        return {"uid": user.uid, "message": "User registered successfully"}
    except firebase_admin.exceptions.AlreadyExistsError:
        raise HTTPException(status_code=400, detail="Email already in use")
    except Exception as e:
        log.error(f"Register error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/verify-login")
def verify_login(req: LoginRequest):
    uid = verify_token(req.id_token)
    user = auth.get_user(uid)
    log.info(f"Login verified: {user.email}")
    return {
        "uid":          uid,
        "email":        user.email,
        "display_name": user.display_name or "",
    }


@app.post("/save-financial-data")
def save_financial_data(req: FinancialDataRequest):
    uid = verify_token(req.id_token)
    db.collection("users").document(uid) \
      .collection("financial_data").document("latest") \
      .set({**req.data, "saved_at": firestore.SERVER_TIMESTAMP})
    log.info(f"Financial data saved for uid={uid}")
    return {"message": "Financial data saved"}


@app.post("/load-financial-data")
def load_financial_data(req: LoginRequest):
    uid = verify_token(req.id_token)
    doc = db.collection("users").document(uid) \
            .collection("financial_data").document("latest").get()
    if doc.exists:
        return {"data": doc.to_dict()}
    return {"data": None}


# ════════════════════════════════════════════════════════════════
# /send-alerts — upgraded to 5 channels
# ════════════════════════════════════════════════════════════════

@app.post("/send-alerts")
def send_alerts(req: AlertRequest):
    """
    Sends alerts across 5 channels in order:
      1. SMS x N  (existing)
      2. Voice phone call  (existing)
      3. WhatsApp text  (new)
      4. WhatsApp voice note  (new)
      5. Email  (new)

    Each channel is independent — a failure in one does not block the others.
    Returns a detailed result dict so the frontend can show per-channel status.
    """
    uid = verify_token(req.id_token)
    log.info(f"Alert request from uid={uid} to={req.to_number} / {req.to_email}")

    results = {
        "sms":             [],
        "voice_call":      None,
        "whatsapp_text":   None,
        "whatsapp_voice":  None,
        "email":           None,
        "errors":          [],
    }

    # ── Phone validation ─────────────────────────────────────────
    try:
        to_number = normalize_phone(req.to_number)
        log.info(f"Normalised phone: {to_number}")
    except ValueError as e:
        results["errors"].append(str(e))
        # Phone is bad — skip all phone-based channels but still try email
        to_number = None

    # ═══════════════════════════════
    # CHANNEL 1 — SMS (x N messages)
    # ═══════════════════════════════
    if to_number:
        for i, raw_msg in enumerate(req.sms_messages):
            clean_msg = strip_emoji(raw_msg).strip()
            if not clean_msg:
                results["errors"].append(f"SMS {i+1}: empty, skipped")
                continue
            if len(clean_msg) > 1550:
                clean_msg = clean_msg[:1547] + "..."
            try:
                msg = TWILIO_CLIENT.messages.create(
                    body=clean_msg,
                    from_=TWILIO_FROM_NUM,
                    to=to_number,
                )
                log.info(f"SMS {i+1} sent — SID={msg.sid}")
                results["sms"].append({"index": i+1, "sid": msg.sid, "status": msg.status})
            except TwilioRestException as e:
                err = f"SMS {i+1} failed — Twilio {e.code}: {e.msg}"
                log.error(err)
                results["errors"].append(err)
            except Exception as e:
                err = f"SMS {i+1} failed — {e}"
                log.error(err)
                results["errors"].append(err)

    # ═══════════════════════════════
    # CHANNEL 2 — Voice phone call
    # ═══════════════════════════════
    if to_number:
        try:
            twiml = build_twiml(req.voice_message)
            call = TWILIO_CLIENT.calls.create(
                twiml=twiml,
                from_=TWILIO_FROM_NUM,
                to=to_number,
            )
            log.info(f"Voice call initiated — SID={call.sid}")
            results["voice_call"] = {"sid": call.sid, "status": call.status}
        except TwilioRestException as e:
            err = f"Voice call failed — Twilio {e.code}: {e.msg}"
            log.error(err)
            results["errors"].append(err)
        except Exception as e:
            err = f"Voice call failed — {e}"
            log.error(err)
            results["errors"].append(err)

    # ═══════════════════════════════
    # CHANNEL 3 — WhatsApp text
    # ═══════════════════════════════
    if to_number:
        try:
            # Use the first SMS message as the WhatsApp text
            # (WhatsApp supports emoji, so use original not stripped)
            wa_body = req.sms_messages[0] if req.sms_messages else req.voice_message
            results["whatsapp_text"] = send_whatsapp_text(to_number, wa_body)
        except TwilioRestException as e:
            err = f"WhatsApp text failed — Twilio {e.code}: {e.msg}"
            log.error(err)
            results["errors"].append(err)
        except Exception as e:
            err = f"WhatsApp text failed — {e}"
            log.error(err)
            results["errors"].append(err)

    # ═══════════════════════════════
    # CHANNEL 4 — WhatsApp voice note
    # ═══════════════════════════════
    if to_number and FIREBASE_STORAGE_BUCKET:
        try:
            results["whatsapp_voice"] = send_whatsapp_voice(to_number, req.voice_message)
        except TwilioRestException as e:
            err = f"WhatsApp voice failed — Twilio {e.code}: {e.msg}"
            log.error(err)
            results["errors"].append(err)
        except Exception as e:
            err = f"WhatsApp voice failed — {e}"
            log.error(err)
            results["errors"].append(err)
    elif to_number and not FIREBASE_STORAGE_BUCKET:
        results["errors"].append(
            "WhatsApp voice skipped — FIREBASE_STORAGE_BUCKET not set in .env"
        )

    # ═══════════════════════════════
    # CHANNEL 5 — Email
    # ═══════════════════════════════
    if req.to_email:
        try:
            subject = "FDIS Alert — Spending Fluctuation Detected"
            body    = req.voice_message   # voice_message is the most complete text
            results["email"] = send_email_alert(req.to_email, subject, body)
        except Exception as e:
            err = f"Email failed — {e}"
            log.error(err)
            results["errors"].append(err)

    return results


# ════════════════════════════════════════════════════════════════
# Diagnostic endpoint — test all channels at once
# ════════════════════════════════════════════════════════════════

@app.post("/test-alert")
def test_alert(req: LoginRequest):
    """
    Fetches stored phone + email for this user from Firestore and fires
    a test message across all 5 channels. Use this to verify credentials
    without needing to trigger a real fluctuation in the UI.

    Call via: curl -X POST http://localhost:8000/test-alert \
              -H "Content-Type: application/json" \
              -d '{"id_token": "<your_firebase_id_token>"}'
    """
    uid = verify_token(req.id_token)
    doc = db.collection("users").document(uid).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="User profile not found in Firestore")

    user_data = doc.to_dict()
    phone = user_data.get("phone", "")
    email = user_data.get("email", "")

    if not phone:
        raise HTTPException(status_code=400, detail="No phone number stored. Register with a phone number first.")

    test_req = AlertRequest(
        id_token=req.id_token,
        to_number=phone,
        to_email=email,
        sms_messages=[
            "[FDIS Test] Channel 1 of 3: SMS alert is working correctly.",
            "[FDIS Test] Channel 2 of 3: Your spending is being monitored.",
            "[FDIS Test] Channel 3 of 3: Log in to FDIS for your full report.",
        ],
        voice_message=(
            "This is a test alert from FDIS, your Financial Decision Intelligence System. "
            "All alert channels are configured correctly. "
            "SMS, WhatsApp, voice call, and email are active."
        ),
    )
    return send_alerts(test_req)
