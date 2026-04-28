"""
FDIS — Financial Decision Intelligence System
v3.0 — All 4 guide changes implemented:
  1. Credit/Debit card fluctuation smart alert system (SMS + Voice)
  2. Smart savings splitter (67% buffer / 33% debt, auto-redirect on debt=0)
  3. Side Income → Passive Income rename
  4. Expanded India-specific expense categories
Run with: streamlit run app8.py
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go
import pandas as pd
import math

from financial_calculator import calculate_metrics
from risk_model import predict_risk
from decision_engine import generate_decision_report

# ── Auth helpers (new) ──────────────────────────────────────────
from auth_client import firebase_login
import api_client as api

# ════════════════════════════════════════════════════════════════
# TRANSLATIONS  — Tamil · English · Hindi · Telugu
# ════════════════════════════════════════════════════════════════
TRANSLATIONS = {
    # ── Language selector UI ─────────────────────────────────────
    "lang_label": {
        "en": "🌐 Language",
        "ta": "🌐 மொழி",
        "hi": "🌐 भाषा",
        "te": "🌐 భాష",
    },

    # ── Auth ─────────────────────────────────────────────────────
    "sign_in":          {"en":"Sign In →",        "ta":"உள்நுழை →",          "hi":"साइन इन →",       "te":"సైన్ ఇన్ →"},
    "create_account":   {"en":"Create Account →", "ta":"கணக்கு உருவாக்கு →","hi":"खाता बनाएं →",    "te":"ఖాతా తయారు చేయి →"},
    "welcome_back":     {"en":"Welcome back",      "ta":"மீண்டும் வரவேற்கிறோம்","hi":"वापस स्वागत है","te":"తిరిగి స్వాగతం"},
    "email":            {"en":"Email address",     "ta":"மின்னஞ்சல் முகவரி",  "hi":"ईमेल पता",        "te":"ఇమెయిల్ చిరునామా"},
    "password":         {"en":"Password",          "ta":"கடவுச்சொல்",         "hi":"पासवर्ड",         "te":"పాస్‌వర్డ్"},
    "full_name":        {"en":"Full name",         "ta":"முழு பெயர்",         "hi":"पूरा नाम",        "te":"పూర్తి పేరు"},
    "mobile_number":    {"en":"Mobile number",     "ta":"மொபைல் எண்",        "hi":"मोबाइल नंबर",     "te":"మొబైల్ నంబర్"},
    "create_account_title": {"en":"Create your account","ta":"உங்கள் கணக்கை உருவாக்கவும்","hi":"अपना खाता बनाएं","te":"మీ ఖాతాను తయారు చేయండి"},
    "logout":           {"en":"Logout",            "ta":"வெளியேறு",           "hi":"लॉगआउट",         "te":"లాగ్ అవుట్"},

    # ── Sidebar sections ──────────────────────────────────────────
    "core_financials":  {"en":"Core Financials",   "ta":"மூல நிதிகள்",        "hi":"मूल वित्त",       "te":"ప్రధాన ఆర్థికాలు"},
    "spending_breakdown":{"en":"Spending Breakdown","ta":"செலவு விவரம்",       "hi":"व्यय विवरण",      "te":"వ్యయ వివరాలు"},
    "monthly_history":  {"en":"Monthly History (for Fluctuation Alerts)","ta":"மாத வரலாறு (ஏற்ற இறக்க எச்சரிக்கைகளுக்கு)","hi":"मासिक इतिहास (उतार-चढ़ाव अलर्ट के लिए)","te":"నెలవారీ చరిత్ర (హెచ్చుతగ్గు హెచ్చరికలకు)"},
    "your_skills":      {"en":"Your Skills",        "ta":"உங்கள் திறன்கள்",   "hi":"आपके कौशल",       "te":"మీ నైపుణ్యాలు"},
    "alert_settings":   {"en":"Alert Settings",    "ta":"எச்சரிக்கை அமைப்புகள்","hi":"अलर्ट सेटिंग्स","te":"హెచ్చరిక సెట్టింగులు"},

    # ── Sidebar inputs ────────────────────────────────────────────
    "monthly_income":   {"en":"Monthly Income (₹)",          "ta":"மாத வருமானம் (₹)",      "hi":"मासिक आय (₹)",          "te":"నెలవారీ ఆదాయం (₹)"},
    "monthly_expenses": {"en":"Monthly Expenses (₹)",         "ta":"மாத செலவுகள் (₹)",      "hi":"मासिक खर्च (₹)",        "te":"నెలవారీ ఖర్చులు (₹)"},
    "total_debt":       {"en":"Total Outstanding Debt (₹)",   "ta":"மொத்த நிலுவை கடன் (₹)","hi":"कुल बकाया ऋण (₹)",     "te":"మొత్తం బాకీ అప్పు (₹)"},
    "savings_balance":  {"en":"Current Savings Balance (₹)",  "ta":"தற்போதைய சேமிப்பு (₹)","hi":"वर्तमान बचत शेष (₹)",  "te":"ప్రస్తుత పొదుపు నిల్వ (₹)"},
    "groceries":        {"en":"Groceries & Household (₹)",    "ta":"மளிகை & வீட்டு (₹)",    "hi":"किराना & घरेलू (₹)",    "te":"కిరాణా & గృహ (₹)"},
    "food_dining":      {"en":"Food & Dining / Eating Out (₹)","ta":"உணவு & சாப்பிடுவது (₹)","hi":"खाना & बाहर खाना (₹)", "te":"ఆహారం & భోజనం (₹)"},
    "fuel":             {"en":"Oil, Gas & Petroleum (₹)",     "ta":"எண்ணெய் & பெட்ரோல் (₹)","hi":"तेल & पेट्रोल (₹)",    "te":"నూనె & పెట్రోల్ (₹)"},
    "electricity":      {"en":"Electricity Bill (₹)",          "ta":"மின்சார கட்டணம் (₹)",   "hi":"बिजली बिल (₹)",         "te":"కరెంటు బిల్లు (₹)"},
    "water":            {"en":"Water Bill (₹)",                "ta":"தண்ணீர் கட்டணம் (₹)",  "hi":"पानी का बिल (₹)",       "te":"నీటి బిల్లు (₹)"},
    "taxes":            {"en":"Taxes (GST/Income/Property ₹)","ta":"வரிகள் (GST/வருமான ₹)", "hi":"टैक्स (GST/आय/संपत्ति ₹)","te":"పన్నులు (GST/ఆదాయం ₹)"},
    "school_fee":       {"en":"School / College Fee (₹ EMI)", "ta":"பள்ளி / கல்லூரி கட்டணம் (₹)","hi":"स्कूल/कॉलेज शुल्क (₹ EMI)","te":"స్కూల్ / కాలేజీ ఫీజు (₹)"},
    "mobile":           {"en":"Mobile Recharge (₹)",           "ta":"மொபைல் ரீசார்ஜ் (₹)",  "hi":"मोबाइल रिचार्ज (₹)",    "te":"మొబైల్ రీఛార్జ్ (₹)"},
    "transport":        {"en":"Transport (₹)",                 "ta":"போக்குவரத்து (₹)",       "hi":"परिवहन (₹)",             "te":"రవాణా (₹)"},
    "entertainment":    {"en":"Entertainment (₹)",             "ta":"பொழுதுபோக்கு (₹)",      "hi":"मनोरंजन (₹)",            "te":"వినోదం (₹)"},
    "shopping":         {"en":"Shopping (₹)",                  "ta":"ஷாப்பிங் (₹)",          "hi":"खरीदारी (₹)",            "te":"షాపింగ్ (₹)"},
    "subscriptions":    {"en":"Subscriptions (₹)",             "ta":"சந்தாக்கள் (₹)",        "hi":"सब्सक्रिप्शन (₹)",       "te":"సభ్యత్వాలు (₹)"},
    "hist_caption":     {"en":"Enter last 6 months spending to detect fluctuations","ta":"ஏற்ற இறக்கங்களை கண்டறிய கடந்த 6 மாத செலவுகளை உள்ளிடவும்","hi":"उतार-चढ़ाव का पता लगाने के लिए पिछले 6 महीनों का खर्च दर्ज करें","te":"హెచ్చుతగ్గులను గుర్తించడానికి గత 6 నెలల ఖర్చులను నమోదు చేయండి"},
    "select_skills":    {"en":"Select skills",                 "ta":"திறன்களை தேர்ந்தெடு",   "hi":"कौशल चुनें",             "te":"నైపుణ్యాలను ఎంచుకోండి"},
    "add_loan":         {"en":"Add loan details",              "ta":"கடன் விவரங்களை சேர்",   "hi":"ऋण विवरण जोड़ें",        "te":"రుణ వివరాలు జోడించండి"},
    "analyze_btn":      {"en":"Analyze My Finances ↗",        "ta":"என் நிதியை பகுப்பாய்வு செய் ↗","hi":"मेरे वित्त का विश्लेषण करें ↗","te":"నా ఆర్థికాలను విశ్లేషించు ↗"},
    "send_alerts":      {"en":"📲 Send Alerts",               "ta":"📲 எச்சரிக்கைகள் அனுப்பு","hi":"📲 अलर्ट भेजें",        "te":"📲 హెచ్చరికలు పంపు"},
    "mobile_alert":     {"en":"Mobile for SMS + Voice",        "ta":"SMS + குரல் எண்",        "hi":"SMS + वॉइस के लिए मोबाइल","te":"SMS + వాయిస్ కోసం మొబైల్"},

    # ── Tab names ────────────────────────────────────────────────
    "tab_ai":           {"en":"🤖  AI Copilot",              "ta":"🤖  ஏஐ கோபிலாட்",           "hi":"🤖  एआई कोपायलट",          "te":"🤖  ఏఐ కోపైలట్"},
    "tab_alerts":       {"en":"🔔  Smart Alerts",            "ta":"🔔  ஸ்மார்ட் எச்சரிக்கைகள்","hi":"🔔  स्मार्ट अलर्ट","te":"🔔  స్మార్ట్ హెచ్చరికలు"},
    "tab_savings":      {"en":"💰  Smart Savings",           "ta":"💰  ஸ்மார்ட் சேமிப்பு",   "hi":"💰  स्मार्ट बचत",    "te":"💰  స్మార్ట్ పొదుపు"},
    "tab_warnings":     {"en":"⚠️  Warnings & Recs",        "ta":"⚠️  எச்சரிக்கை & பரிந்துரைகள்","hi":"⚠️  चेतावनी & सुझाव","te":"⚠️  హెచ్చరికలు & సిఫార్సులు"},
    "tab_spending":     {"en":"📊  Spending Analysis",       "ta":"📊  செலவு பகுப்பாய்வு",   "hi":"📊  व्यय विश्लेषण","te":"📊  వ్యయ విశ్లేషణ"},
    "tab_debt":         {"en":"🏦  Debt Plan",               "ta":"🏦  கடன் திட்டம்",        "hi":"🏦  ऋण योजना",       "te":"🏦  రుణ ప్రణాళిక"},
    "tab_passive":      {"en":"💡  Passive Income & Budget", "ta":"💡  செயலற்ற வருமானம் & பட்ஜெட்","hi":"💡  निष्क्रिय आय & बजट","te":"💡  నిష్క్రియ ఆదాయం & బడ్జెట్"},
    "tab_habits":       {"en":"📅  90-Day Habits",           "ta":"📅  90-நாள் பழக்கங்கள்",  "hi":"📅  90-दिन की आदतें","te":"📅  90-రోజు అలవాట్లు"},

    # ── Section labels ────────────────────────────────────────────
    "spending_history_label": {"en":"Credit / Debit Card Spending History","ta":"கிரெடிட் / டெபிட் கார்டு செலவு வரலாறு","hi":"क्रेडिट/डेबिट कार्ड खर्च इतिहास","te":"క్రెడిట్ / డెబిట్ కార్డ్ వ్యయ చరిత్ర"},
    "smart_savings_alloc": {"en":"Smart Savings Allocation","ta":"ஸ்மார்ட் சேமிப்பு ஒதுக்கீடு","hi":"स्मार्ट बचत आवंटन","te":"స్మార్ట్ పొదుపు కేటాయింపు"},
    "warnings_detected": {"en":"Warnings Detected","ta":"கண்டறியப்பட்ட எச்சரிக்கைகள்","hi":"चेतावनियाँ पाई गईं","te":"గుర్తించిన హెచ్చరికలు"},
    "recommendations":  {"en":"Recommendations","ta":"பரிந்துரைகள்","hi":"सुझाव","te":"సిఫార్సులు"},
    "benchmarks":       {"en":"Metrics vs Healthy Benchmarks","ta":"அளவீடுகள் vs ஆரோக்கிய தரநிலைகள்","hi":"मेट्रिक्स बनाम स्वस्थ मानदंड","te":"కొలమానాలు vs ఆరోగ్యకర ప్రమాణాలు"},
    "spending_by_cat":  {"en":"Spending breakdown by category","ta":"வகை வாரியாக செலவு விவரம்","hi":"श्रेणी अनुसार व्यय","te":"వర్గం వారీగా వ్యయం"},
    "actual_vs_rule":   {"en":"Actual vs 50/30/20 rule","ta":"உண்மை vs 50/30/20 விதி","hi":"वास्तविक बनाम 50/30/20 नियम","te":"వాస్తవం vs 50/30/20 నియమం"},
    "expense_cuts":     {"en":"Expense Cut Suggestions","ta":"செலவு குறைப்பு பரிந்துரைகள்","hi":"खर्च में कटौती के सुझाव","te":"వ్యయ కోత సూచనలు"},
    "debt_plan_label":  {"en":"Recommended Strategy","ta":"பரிந்துரைக்கப்பட்ட உத்தி","hi":"अनुशंसित रणनीति","te":"సిఫార్సు చేసిన వ్యూహం"},
    "monthly_schedule": {"en":"Monthly Repayment Schedule — First 12 Months","ta":"மாத திருப்பிச் செலுத்தும் அட்டவணை — முதல் 12 மாதங்கள்","hi":"मासिक पुनर्भुगतान योजना — पहले 12 महीने","te":"నెలవారీ చెల్లింపు షెడ్యూల్ — మొదటి 12 నెలలు"},
    "passive_income":   {"en":"✨ Passive Income Opportunities","ta":"✨ செயலற்ற வருமான வாய்ப்புகள்","hi":"✨ निष्क्रिय आय के अवसर","te":"✨ నిష్క్రియ ఆదాయ అవకాశాలు"},
    "passive_streams":  {"en":"Passive Income Streams","ta":"செயலற்ற வருமான ஓட்டங்கள்","hi":"निष्क्रिय आय स्रोत","te":"నిష్క్రియ ఆదాయ ప్రవాహాలు"},
    "budget_rule":      {"en":"50 / 30 / 20 Budget Rule","ta":"50 / 30 / 20 பட்ஜெட் விதி","hi":"50 / 30 / 20 बजट नियम","te":"50 / 30 / 20 బడ్జెట్ నియమం"},
    "habits_title":     {"en":"Your 90-Day Financial Reset","ta":"உங்கள் 90-நாள் நிதி மறுமொழி","hi":"आपका 90-दिन का वित्तीय रीसेट","te":"మీ 90-రోజు ఆర్థిక రీసెట్"},
    "habits_sub":       {"en":"Small consistent actions create compounding financial change. Follow these weekly milestones.","ta":"சிறிய நிலையான செயல்கள் கூட்டு நிதி மாற்றத்தை உருவாக்கும். இந்த வாராந்திர இலக்குகளை பின்பற்றவும்.","hi":"छोटे निरंतर कार्य चक्रवृद्धि वित्तीय परिवर्तन लाते हैं। इन साप्ताहिक मील के पत्थर का पालन करें।","te":"చిన్న స్థిరమైన చర్యలు సమ్మేళన ఆర్థిక మార్పును సృష్టిస్తాయి. ఈ వారపు మైలురాళ్ళను అనుసరించండి."},
    "detection_logic":  {"en":"Detection Logic","ta":"கண்டறிதல் தர்க்கம்","hi":"पहचान तर्क","te":"గుర్తింపు తర్కం"},
    "risk_level":       {"en":"Risk Level","ta":"ரிஸ்க் நிலை","hi":"जोखिम स्तर","te":"రిస్క్ స్థాయి"},
    "hero_title":       {"en":"Financial Decision Intelligence System","ta":"நிதி முடிவு நுண்ணறிவு அமைப்பு","hi":"वित्तीय निर्णय बुद्धिमत्ता प्रणाली","te":"ఆర్థిక నిర్ణయ మేధావి వ్యవస్థ"},
    "hero_sub":         {"en":"AI-POWERED · ML RISK PREDICTION · PERSONALISED DECISION PLANS · SMART ALERTS","ta":"AI-ஆதரவு · ML ரிஸ்க் கணிப்பு · தனிப்பட்ட முடிவு திட்டங்கள் · ஸ்மார்ட் எச்சரிக்கைகள்","hi":"AI-संचालित · ML जोखिम पूर्वानुमान · व्यक्तिगत निर्णय योजनाएं · स्मार्ट अलर्ट","te":"AI-ఆధారిత · ML రిస్క్ అంచనా · వ్యక్తిగత నిర్ణయ ప్రణాళికలు · స్మార్ట్ హెచ్చరికలు"},

    # ── KPI labels ────────────────────────────────────────────────
    "monthly_savings_kpi": {"en":"Monthly Savings",  "ta":"மாத சேமிப்பு",    "hi":"मासिक बचत",      "te":"నెలవారీ పొదుపు"},
    "savings_rate_kpi":    {"en":"Savings Rate",     "ta":"சேமிப்பு விகிதம்","hi":"बचत दर",          "te":"పొదుపు రేటు"},
    "debt_ratio_kpi":      {"en":"Debt Ratio",       "ta":"கடன் விகிதம்",    "hi":"ऋण अनुपात",      "te":"రుణ నిష్పత్తి"},
    "health_score_kpi":    {"en":"Health Score",     "ta":"ஆரோக்கிய ஸ்கோர்","hi":"स्वास्थ्य स्कोर","te":"ఆరోగ్య స్కోరు"},
    "stress_score_kpi":    {"en":"Stress Score",     "ta":"மன அழுத்த ஸ்கோர்","hi":"तनाव स्कोर",      "te":"ఒత్తిడి స్కోరు"},

    # ── Feature cards (landing) ────────────────────────────────────
    "feat_analytics":   {"en":"Analytics Engine","ta":"பகுப்பாய்வு இயந்திரம்","hi":"विश्लेषण इंजन","te":"విశ్లేషణ ఇంజిన్"},
    "feat_ml":          {"en":"ML Risk Classifier","ta":"ML ரிஸ்க் வகைப்படுத்தி","hi":"ML जोखिम वर्गीकरण","te":"ML రిస్క్ వర్గీకరణ"},
    "feat_decision":    {"en":"Decision Intelligence","ta":"முடிவு நுண்ணறிவு","hi":"निर्णय बुद्धिमत्ता","te":"నిర్ణయ మేధావి"},
    "feat_enter_msg":   {"en":"👈  Enter your financial details in the sidebar, then click **Analyze My Finances** to generate your full AI-powered report.","ta":"👈  பக்கப்பட்டியில் உங்கள் நிதி விவரங்களை உள்ளிட்டு, முழு AI அறிக்கையை உருவாக்க **என் நிதியை பகுப்பாய்வு செய்** என்பதை கிளிக் செய்யவும்.","hi":"👈  साइडबार में अपनी वित्तीय जानकारी दर्ज करें, फिर पूरी AI रिपोर्ट के लिए **मेरे वित्त का विश्लेषण करें** पर क्लिक करें।","te":"👈  సైడ్‌బార్‌లో మీ ఆర్థిక వివరాలను నమోదు చేయండి, తర్వాత **నా ఆర్థికాలను విశ్లేషించు** క్లిక్ చేయండి."},
    "unpredictable_section": {"en":"Unpredictable Expenses & Actions", "ta":"கணிக்க முடியாத செலவுகள் & நடவடிக்கைகள்", "hi":"अप्रत्याशित व्यय और क्रियाएं", "te":"ఊహించని ఖర్చులు & చర్యలు"},
    "unpredictable_exp": {"en":"Unpredictable Expenses (₹)", "ta":"கணிக்க முடியாத செலவுகள் (₹)", "hi":"अप्रत्याशित व्यय (₹)", "te":"ఊహించని ఖర్చులు (₹)"},
    "use_savings_debt": {"en":"Spend savings in debt to reduce debt period", "ta":"கடன் காலத்தை குறைக்க சேமிப்பை கடனில் செலவிடவும்", "hi":"ऋण अवधि कम करने के लिए बचत को ऋण में खर्च करें", "te":"అప్పు కాలాన్ని తగ్గించడానికి పొదుపును అప్పులో ఖర్చు చేయండి"},
    "savings_debt_info": {"en":"💡 You chose to spend **₹{amt}** of your savings on your debt. Your starting debt has been reduced, shortening your debt period!", "ta":"💡 உங்கள் கடனுக்காக **₹{amt}** சேமிப்பை செலவிட தேர்ந்தெடுத்துள்ளீர்கள். உங்கள் கடன் குறைக்கப்பட்டது!", "hi":"💡 आपने अपने कर्ज पर अपनी बचत का **₹{amt}** खर्च करना चुना है। आपका कर्ज कम हो गया है!", "te":"💡 మీరు మీ అప్పు కోసం మీ పొదుపు నుండి **₹{amt}** ఖర్చు చేయాలని ఎంచుకున్నారు. మీ అప్పు తగ్గింది!"},
}


def t(key: str) -> str:
    """Return translated string for the current session language (default: en)."""
    lang = st.session_state.get("lang", "en")
    entry = TRANSLATIONS.get(key, {})
    return entry.get(lang, entry.get("en", key))


st.set_page_config(
    page_title="FDIS · Financial Decision Intelligence",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ════════════════════════════════════════════════════════════════
# AUTH GATE — shown before any financial UI
# ════════════════════════════════════════════════════════════════
def _auth_ui():
    """Login / Register screen — clean centered layout."""
    # ── Language selector (top of auth screen) ───────────────────
    _lc1, _lc2, _lc3, _lc4, _ = st.columns([1,1,1,1,4])
    for _col, _code, _label in [(_lc1,"en","🇬🇧 EN"), (_lc2,"ta","🇮🇳 தமிழ்"), (_lc3,"hi","🇮🇳 हिंदी"), (_lc4,"te","🇮🇳 తెలుగు")]:
        if _col.button(_label, key=f"auth_lang_{_code}", use_container_width=True):
            st.session_state["lang"] = _code
            st.rerun()
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <style>
    /* ── Auth page — Enhanced Professional Design ── */
    [data-testid="stAppViewContainer"] {
        background: #e0e5ec !important;
    }
    [data-testid="stSidebarNav"], [data-testid="stSidebar"] { display: none !important; }
    header[data-testid="stHeader"] { background: transparent !important; }

    .auth-container { padding: 3.5rem 0 1rem; text-align: center; }
    .auth-logo-row { display:flex; align-items:center; gap:20px; justify-content:center; margin-bottom:1rem; perspective: 1000px; }
    .auth-logo-icon {
        width: 80px; height: 80px; border-radius: 24px;
        background: #e0e5ec;
        display: flex; align-items: center; justify-content: center;
        font-size: 38px; color: #31344b; line-height: 1;
        box-shadow: 9px 9px 16px rgba(163,177,198,0.6), -9px -9px 16px rgba(255,255,255, 0.6), inset 3px 3px 6px rgba(255,255,255,0.5);
        transform: rotateX(15deg) rotateY(-15deg);
    }
    .auth-logo-text {
        font-size: 3.5rem; font-weight: 900; letter-spacing: -0.05em;
        background: linear-gradient(135deg, #1e293b, #475569);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        text-shadow: 2px 2px 4px rgba(163,177,198,0.5);
    }
    .auth-tagline {
        font-size: 0.95rem; font-weight: 800; letter-spacing: 0.25em; text-transform: uppercase; color: #64748b; text-align: center; margin-bottom: 3.5rem; text-shadow: 1px 1px 2px #fff;
    }
    [data-testid="stTabs"] [data-baseweb="tab-panel"], [data-testid="stTabs"] [role="tabpanel"] {
        background: #e0e5ec;
        border-radius: 36px !important; 
        padding: 2.5rem 3.5rem 2.8rem !important;
        box-shadow: 12px 12px 24px rgba(163,177,198,0.6), -12px -12px 24px rgba(255,255,255, 0.7) !important;
        border: none !important;
        margin-top: 1rem;
    }
    .auth-card-title {
        font-size: 1.45rem; font-weight: 900; color: #31344b;
        margin-bottom: 2rem; padding-bottom: 1.2rem;
        border-bottom: 2px solid rgba(255,255,255,0.6); text-align: center;
        text-shadow: 1px 1px 1px #fff;
    }
    .auth-footer {
        font-size: 0.85rem; color: #64748b; text-align: center; margin-top: 3rem; letter-spacing: 0.05em; font-weight: 600; text-shadow: 1px 1px 1px #fff;
    }
    [data-testid="stTextInput"] label {
        font-size: 0.75rem !important; font-weight: 800 !important; letter-spacing: 0.1em !important; text-transform: uppercase !important; color: #475569 !important; padding-bottom: 5px !important; text-shadow: 1px 1px 1px #fff;
    }
    [data-testid="stTextInput"] input {
        border-radius: 14px !important;
        background: #e0e5ec !important;
        border: none !important;
        box-shadow: inset 6px 6px 10px 0 rgba(163,177,198, 0.6), inset -6px -6px 10px 0 rgba(255,255,255, 0.7) !important;
        padding: 0.8rem 1.2rem !important; font-size: 0.95rem !important; color: #31344b !important;
        transition: all 0.3s ease !important;
    }
    [data-testid="stTextInput"] input:focus {
        box-shadow: inset 8px 8px 14px 0 rgba(163,177,198, 0.7), inset -8px -8px 14px 0 rgba(255,255,255, 0.8), 0 0 0 3px rgba(37,99,235,0.2) !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        margin-bottom: 3rem !important;
        background: #e0e5ec !important;
        border-radius: 20px !important; padding: 8px !important;
        box-shadow: inset 4px 4px 8px rgba(163,177,198, 0.6), inset -4px -4px 8px rgba(255,255,255, 0.7) !important;
        justify-content: center !important; gap: 10px !important; border:none !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab"] {
        padding: 0.8rem 2rem !important; border-radius: 14px !important; font-size: 0.9rem !important;
        background: transparent !important; color: #64748b !important; font-weight:700 !important;
    }
    [data-testid="stTabs"] [aria-selected="true"] {
        background: #e0e5ec !important; color: #2563eb !important;
        box-shadow: 6px 6px 12px rgba(163,177,198,0.5), -6px -6px 12px rgba(255,255,255, 0.8) !important;
    }
    button[kind="primary"] {
        border-radius: 14px !important; padding: 1.2rem 2rem !important; font-size: 0.95rem !important; letter-spacing: 0.06em !important; font-weight: 800 !important; text-transform: uppercase !important;
        background: #e0e5ec !important; border: none !important; color: #2563eb !important;
        box-shadow: 8px 8px 16px rgba(163,177,198,0.6), -8px -8px 16px rgba(255,255,255, 0.7) !important;
        transition: all 0.2s ease !important;
    }
    button[kind="primary"]:active {
        box-shadow: inset 6px 6px 10px rgba(163,177,198,0.6), inset -6px -6px 10px rgba(255,255,255, 0.7) !important;
        color: #1e40af !important;
        transform: scale(0.98) !important;
    }
    .main .block-container { max-width: 1200px !important; padding-top: 2rem !important; }
    </style>
    """, unsafe_allow_html=True)

    # ── Centered column ──────────────────────────────────────────
    _, col, _ = st.columns([1, 1.4, 1])
    with col:
        st.markdown("""
        <div class="auth-container">
            <div class="auth-logo-row">
                <div class="auth-logo-icon">📈</div>
                <div class="auth-logo-text">FDIS</div>
            </div>
            <div class="auth-tagline">Financial Decision Intelligence System</div>
        </div>
        """, unsafe_allow_html=True)

        tab_login, tab_register = st.tabs(["  Sign In  ", "  Create Account  "])

        # ── LOGIN ─────────────────────────────────────────────────
        with tab_login:
            st.markdown(f'<div class="auth-card-title">{t("welcome_back")}</div>', unsafe_allow_html=True)
            email    = st.text_input(t("email"), key="login_email",
                                     placeholder="you@example.com")
            password = st.text_input(t("password"), key="login_password",
                                     type="password", placeholder="Enter your password")
            st.write("")
            if st.button(t("sign_in"), key="login_btn",
                         use_container_width=True, type="primary"):
                if not email or not password:
                    st.error("Please enter your email and password.")
                else:
                    with st.spinner("Signing in…"):
                        try:
                            creds = firebase_login(email, password)
                            user  = api.verify_login(creds["id_token"])
                            st.session_state.update({
                                "id_token":      creds["id_token"],
                                "uid":           user["uid"],
                                "email":         user["email"],
                                "display_name":  user.get("display_name") or email.split("@")[0],
                                "authenticated": True,
                            })
                            saved = api.load_financial_data(creds["id_token"])
                            if saved:
                                st.session_state["saved_data"] = saved
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))
            st.markdown('<div class="auth-footer">FDIS v3.0 &nbsp;·&nbsp; CIP Project — SCSVMVDU</div>',
                        unsafe_allow_html=True)

        # ── REGISTER ──────────────────────────────────────────────
        with tab_register:
            st.markdown(f'<div class="auth-card-title">{t("create_account_title")}</div>',
                        unsafe_allow_html=True)
            reg_name  = st.text_input(t("full_name"), key="reg_name",
                                      placeholder="Arjun Kumar")
            reg_email = st.text_input(t("email"), key="reg_email",
                                      placeholder="you@example.com")
            reg_phone = st.text_input(t("mobile_number"), key="reg_phone",
                                      placeholder="+919876543210",
                                      help="Used for SMS and voice alerts. Indian 10-digit numbers accepted.")
            reg_pass  = st.text_input(t("password"), key="reg_pass",
                                      type="password",
                                      placeholder="At least 6 characters")
            st.write("")
            if st.button(t("create_account"), key="reg_btn",
                         use_container_width=True, type="primary"):
                if not all([reg_name, reg_email, reg_pass]):
                    st.error("Name, email, and password are required.")
                elif len(reg_pass) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    with st.spinner("Creating your account…"):
                        try:
                            api.register_user(reg_email, reg_pass, reg_name, reg_phone)
                            st.success("✅ Account created! Switch to Sign In to login.")
                        except Exception as e:
                            st.error(str(e))
            st.markdown('<div class="auth-footer">Your data is stored securely in Firebase.</div>',
                        unsafe_allow_html=True)


# Session gate — show auth UI until logged in
if not st.session_state.get("authenticated"):
    _auth_ui()
    st.stop()

# ── Logged-in header bar ─────────────────────────────────────────
_name = st.session_state.get("display_name", "User")
_email = st.session_state.get("email", "")
col_brand, col_user = st.columns([8, 2])
with col_user:
    with st.expander(f"👤 {_name}", expanded=False):
        st.caption(_email)
        if st.button(t("logout"), use_container_width=True):
            for k in ["authenticated","id_token","uid","email","display_name","saved_data"]:
                st.session_state.pop(k, None)
            st.rerun()
# ════════════════════════════════════════════════════════════════

# ─────────────────────────────────────────────────
# CHANGE 1 — Fluctuation Detection Logic
# ─────────────────────────────────────────────────
def detect_fluctuation(spending_series: dict, threshold: float = 0.30):
    """
    Detect month-over-month spending fluctuations.
    spending_series: {"Jan": 45000, "Feb": 48000, ...}
    Returns list of flagged dicts with month, change%, direction.
    """
    months  = list(spending_series.keys())
    amounts = list(spending_series.values())
    flags   = []
    for i in range(1, len(amounts)):
        prev = amounts[i - 1]
        curr = amounts[i]
        if prev == 0:
            continue
        change_pct = (curr - prev) / prev
        if abs(change_pct) >= threshold:
            flags.append({
                "month":      months[i],
                "prev_month": months[i - 1],
                "prev_amt":   prev,
                "curr_amt":   curr,
                "change_pct": round(change_pct * 100, 1),
                "direction":  "spike" if change_pct > 0 else "drop",
            })
    return flags


def build_alert_messages(flag: dict) -> list:
    """Build 3 SMS + 1 voice alert messages for a fluctuation."""
    direction_word = "increased" if flag["direction"] == "spike" else "dropped"
    pct            = abs(flag["change_pct"])
    curr           = flag["curr_amt"]
    prev           = flag["prev_amt"]
    month          = flag["month"]
    prev_month     = flag["prev_month"]

    sms1 = (f"📊 FDIS Alert — SMS 1/3: Your spending in {month} is ₹{curr:,.0f}, "
            f"which has {direction_word} by {pct:.1f}% compared to {prev_month} (₹{prev:,.0f}). "
            f"Please review your expenses.")

    sms2 = (f"⚠️ FDIS Alert — SMS 2/3: Spending fluctuation detected! "
            f"₹{abs(curr - prev):,.0f} {'more' if flag['direction']=='spike' else 'less'} spent in {month} vs {prev_month}. "
            f"Check if this is an unplanned expense. Log into FDIS for details.")

    sms3 = (f"🚨 FDIS Alert — SMS 3/3: Critical spending change of {pct:.1f}% detected in {month}. "
            f"If this is unexpected, review your Credit/Debit card statements immediately "
            f"and update your budget plan in FDIS.")

    voice = (f"FDIS Voice Alert. Urgent financial notice. "
             f"Your spending has {direction_word} by {pct:.0f} percent in {month}. "
             f"From rupees {prev:,.0f} in {prev_month} to rupees {curr:,.0f} in {month}. "
             f"Please review your card transactions and take corrective action. "
             f"Log in to FDIS for your updated financial report.")

    return [sms1, sms2, sms3, voice]


# ─────────────────────────────────────────────────
# CHANGE 2 — Smart Savings Splitter Logic
# ─────────────────────────────────────────────────
def split_savings(monthly_savings: float, debt_remaining: float):
    """
    Split savings:  67% → unpredictable/emergency buffer
                    33% → debt settlement
    If debt == 0, 100% goes to savings (no split needed).
    Returns dict with allocation details.
    """
    if monthly_savings <= 0:
        return {
            "buffer":        0,
            "debt_payment":  0,
            "extra_savings": 0,
            "debt_cleared":  debt_remaining <= 0,
            "total_savings": 0,
        }

    if debt_remaining <= 0:
        # Debt is cleared — full savings goes back
        return {
            "buffer":        round(monthly_savings * 0.67, 2),
            "debt_payment":  0,
            "extra_savings": round(monthly_savings * 0.33, 2),  # redirected
            "debt_cleared":  True,
            "total_savings": round(monthly_savings, 2),
        }

    buffer       = round(monthly_savings * 0.67, 2)
    debt_payment = round(monthly_savings * 0.33, 2)

    return {
        "buffer":        buffer,
        "debt_payment":  debt_payment,
        "extra_savings": 0,
        "debt_cleared":  False,
        "total_savings": monthly_savings,
    }


# ─────────────────────────────────────────────────
# CSS
# ─────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif !important;
    background-color: #e0e5ec !important; 
    color: #31344b !important;
}
.main .block-container { padding: 1.8rem 2.6rem 3rem; max-width: 1440px; background: transparent; perspective: 1500px; }

[data-testid="stSidebar"] {
    background: #e0e5ec !important;
    border-right: 1px solid rgba(255,255,255,0.4) !important;
    box-shadow: 12px 0 24px rgba(163,177,198,0.4) !important;
}
[data-testid="stSidebar"] * { color: #31344b !important; }
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] .stNumberInput input {
    background: #e0e5ec !important;
    border: none !important;
    box-shadow: inset 4px 4px 8px rgba(163,177,198,0.5), inset -4px -4px 8px rgba(255,255,255,0.8) !important;
    color: #31344b !important;
    border-radius: 12px !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.88rem !important;
    padding: 0.55rem 0.85rem !important;
    transition: all 0.2s;
}
[data-testid="stSidebar"] input:focus {
    box-shadow: inset 6px 6px 12px rgba(163,177,198,0.6), inset -6px -6px 12px rgba(255,255,255,0.9), 0 0 0 3px rgba(37,99,235,0.2) !important;
}
[data-testid="stSidebar"] label {
    color: #5a6e90 !important; font-size: 0.8rem !important; font-weight: 800 !important; letter-spacing: .08em !important; text-transform: uppercase !important; text-shadow: 1px 1px 1px #fff;
}
.stMultiSelect > div > div {
    background: #e0e5ec !important;
    border: none !important;
    border-radius: 12px !important;
    box-shadow: inset 4px 4px 8px rgba(163,177,198,0.5), inset -4px -4px 8px rgba(255,255,255,0.8) !important;
}
.stMultiSelect span { color: #31344b !important; }

[data-testid="stSidebar"] [data-testid="stNumberInput"] button {
    background: #e0e5ec !important;
    border: none !important;
    box-shadow: 3px 3px 6px rgba(163,177,198,0.5), -3px -3px 6px rgba(255,255,255,0.8) !important;
    color: #2563eb !important; border-radius: 8px !important; margin: 0 2px !important;
}
[data-testid="stSidebar"] [data-testid="stNumberInput"] button:active {
    box-shadow: inset 2px 2px 4px rgba(163,177,198,0.5), inset -2px -2px 4px rgba(255,255,255,0.8) !important;
}

.stButton > button {
    background: #e0e5ec !important;
    color: #2563eb !important;
    border: none !important;
    border-radius: 14px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 800 !important; font-size: 0.9rem !important; letter-spacing: .08em !important;
    padding: 0.85rem 1.5rem !important; text-transform: uppercase;
    box-shadow: 8px 8px 16px rgba(163,177,198,0.6), -8px -8px 16px rgba(255,255,255,0.8) !important;
    transition: all .15s !important;
}
.stButton > button:active {
    box-shadow: inset 6px 6px 12px rgba(163,177,198,0.6), inset -6px -6px 12px rgba(255,255,255,0.8) !important;
    transform: scale(0.98) !important;
}
.stButton > button:hover {
    color: #1d4ed8 !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background: #e0e5ec !important;
    border-radius: 18px !important; padding: 8px !important;
    box-shadow: inset 5px 5px 10px rgba(163,177,198,0.5), inset -5px -5px 10px rgba(255,255,255,0.8) !important;
    border: none !important; gap: 8px !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important; color: #5a6e90 !important; border-radius: 12px !important; font-weight: 700 !important; font-size: 0.85rem !important; padding: 0.6rem 1.4rem !important;
}
.stTabs [aria-selected="true"] {
    background: #e0e5ec !important; color: #2563eb !important;
    box-shadow: 4px 4px 8px rgba(163,177,198,0.4), -4px -4px 8px rgba(255,255,255,0.8) !important;
}

/* Metrics / KPIs */
[data-testid="stMetric"] {
    background: #e0e5ec !important; border: none !important; border-radius: 20px !important;
    padding: 1.4rem 1.6rem !important;
    box-shadow: 9px 9px 18px rgba(163,177,198,0.5), -9px -9px 18px rgba(255,255,255,0.8), inset 2px 2px 4px rgba(255,255,255,0.3) !important;
    transition: all .2s; position: relative; overflow: hidden;
    transform-style: preserve-3d;
}
[data-testid="stMetric"]::before { content: none; }
[data-testid="stMetric"]:hover {
    transform: translateY(-4px) rotateX(4deg) scale(1.02);
    box-shadow: 12px 12px 24px rgba(163,177,198,0.6), -12px -12px 24px rgba(255,255,255,0.9), inset 2px 2px 4px rgba(255,255,255,0.4) !important;
}
[data-testid="stMetricLabel"] p {
    color: #64748b !important; font-size: 0.8rem !important; font-weight: 800 !important; text-transform: uppercase !important; letter-spacing: .1em !important; text-shadow: 1px 1px 1px #fff; transform: translateZ(10px);
}
[data-testid="stMetricValue"] {
    color: #31344b !important; font-family: 'DM Mono', monospace !important; font-size: 1.6rem !important; font-weight: 600 !important;
    transform: translateZ(15px); text-shadow: 1px 1px 2px rgba(163,177,198,0.3);
}
[data-testid="stMetricDelta"] { font-size: 0.78rem !important; font-weight: 800 !important; transform: translateZ(12px); }

hr { border-color: rgba(163,177,198,0.3) !important; border-width: 2px !important; box-shadow: 0 1px 1px rgba(255,255,255,0.8) !important; }
.stInfo { background: #e0e5ec !important; color:#2d55c8 !important; border:none !important; border-radius:14px !important; box-shadow: inset 4px 4px 8px rgba(163,177,198,0.4), inset -4px -4px 8px rgba(255,255,255,0.8), -4px -4px 8px rgba(255,255,255,0.5), 4px 4px 8px rgba(163,177,198,0.3) !important; border-left: 6px solid #4f7df3 !important; padding:1.2rem !important; }
.stSuccess { background:#e0e5ec !important; color:#166534 !important; border:none !important; border-left: 6px solid #22c55e !important; border-radius:14px !important; box-shadow: inset 4px 4px 8px rgba(163,177,198,0.4), inset -4px -4px 8px rgba(255,255,255,0.8), -4px -4px 8px rgba(255,255,255,0.5), 4px 4px 8px rgba(163,177,198,0.3) !important; padding:1.2rem !important; }
.stWarning { background:#e0e5ec !important; color:#854d0e !important; border:none !important; border-left: 6px solid #f59e0b !important; border-radius:14px !important; box-shadow: inset 4px 4px 8px rgba(163,177,198,0.4), inset -4px -4px 8px rgba(255,255,255,0.8), -4px -4px 8px rgba(255,255,255,0.5), 4px 4px 8px rgba(163,177,198,0.3) !important; padding:1.2rem !important; }
[data-testid="stDataFrameContainer"] { border-radius:18px !important; border:none !important; background: #e0e5ec !important; box-shadow: inset 6px 6px 12px rgba(163,177,198,0.5), inset -6px -6px 12px rgba(255,255,255,0.8) !important; padding: 10px !important; overflow:hidden !important; }
.stMarkdown p, .stMarkdown li { color: #31344b !important; }

/* ── 3D FDIS Components ── */
.fdis-hero {
    background: #e0e5ec;
    border-radius: 24px; padding: 2.5rem 3rem 2.2rem; margin-bottom: 2.2rem;
    box-shadow: 12px 12px 24px rgba(163,177,198,0.5), -12px -12px 24px rgba(255,255,255,0.8), inset 2px 2px 4px rgba(255,255,255,0.5);
    position: relative; overflow: hidden;
    transform-style: preserve-3d; transform: perspective(1000px) rotateX(2deg);
}
.fdis-hero::after { content: none; }
.fdis-hero-title {
    font-size: 2.2rem; font-weight: 800; letter-spacing: -0.02em;
    color: #2563eb; text-shadow: 2px 2px 4px rgba(163,177,198,0.5), -1px -1px 2px rgba(255,255,255,1);
    line-height: 1.2; margin-bottom: .6rem;
    transform: translateZ(20px); display: inline-block;
}
.fdis-hero-sub { font-size: .8rem; font-weight: 800; letter-spacing: .15em; color: #5a6e90; transform: translateZ(10px); text-shadow: 1px 1px 1px #fff; display: inline-block; }

.sidebar-logo { padding:1rem 0 .8rem; }
.sidebar-logo-title { font-size:1.6rem; font-weight:900; color: #2563eb; text-shadow: 2px 2px 4px rgba(163,177,198,0.5), -1px -1px 1px #fff; }
.sidebar-logo-sub { font-size:.68rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:#64748b; margin-top:4px; text-shadow: 1px 1px 1px #fff; }
.sb-section { font-size:.7rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:#5a6e90; margin-bottom:.8rem; padding-bottom:.4rem; border-bottom: 2px solid rgba(255,255,255,0.6); text-shadow: 1px 1px 1px #fff; }
.section-label { font-size:0.8rem; font-weight:800; letter-spacing:.15em; text-transform:uppercase; color:#5a6e90; padding:1.2rem 0 .6rem; border-bottom: 2px solid rgba(255,255,255,0.6); margin-bottom:1rem; text-shadow: 1px 1px 1px #fff; }

@keyframes float3d {
    0%   { transform: perspective(1200px) rotateX(6deg) rotateY(-3deg) translateY(0px); box-shadow: 12px 12px 24px rgba(163,177,198,0.5), -12px -12px 24px rgba(255,255,255,0.8), inset 2px 2px 4px rgba(255,255,255,0.5); }
    50%  { transform: perspective(1200px) rotateX(-2deg) rotateY(5deg) translateY(-8px); box-shadow: 18px 18px 36px rgba(163,177,198,0.55), -18px -18px 36px rgba(255,255,255,0.9), inset 2px 2px 4px rgba(255,255,255,0.5); }
    100% { transform: perspective(1200px) rotateX(6deg) rotateY(-3deg) translateY(0px); box-shadow: 12px 12px 24px rgba(163,177,198,0.5), -12px -12px 24px rgba(255,255,255,0.8), inset 2px 2px 4px rgba(255,255,255,0.5); }
}

.kpi-card {
    background: #e0e5ec; border: none !important; border-radius: 20px;
    padding: 1.6rem 1.8rem; margin-bottom: 1.2rem; color: #31344b;
    box-shadow: 8px 8px 16px rgba(163,177,198,0.5), -8px -8px 16px rgba(255,255,255,0.8), inset 2px 2px 4px rgba(255,255,255,0.5);
    transition: all .2s; transform-style: preserve-3d;
}
.kpi-card:hover { transform: translateY(-5px) rotateX(2deg); box-shadow: 12px 12px 24px rgba(163,177,198,0.6), -12px -12px 24px rgba(255,255,255,0.9); }

.chart-card { 
    background: #e0e5ec; border: none; border-radius: 24px; padding: 1.5rem 1.5rem .6rem; margin-bottom: 1.5rem; 
    transform-style: preserve-3d;
    animation: float3d 8s ease-in-out infinite;
    transition: all 0.4s cubic-bezier(0.25, 0.8, 0.25, 1);
}
.chart-card:hover {
    animation-play-state: paused;
    transform: perspective(1200px) rotateX(0deg) rotateY(0deg) translateZ(40px) scale(1.03) !important;
    box-shadow: 25px 25px 50px rgba(163,177,198,0.65), -25px -25px 50px rgba(255,255,255,1), inset 4px 4px 8px rgba(255,255,255,0.6) !important;
    z-index: 100;
}
.chart-card > div { transform: translateZ(25px); }

.pill { display:inline-block; padding:6px 18px; border-radius:24px; font-size:.8rem; font-weight:800; letter-spacing:.05em; box-shadow: 3px 3px 6px rgba(163,177,198,0.4), -3px -3px 6px rgba(255,255,255,0.8); }
.pill-low    { background:#e0e5ec; color:#166534; border:none; }
.pill-medium { background:#e0e5ec; color:#b45309; border:none; }
.pill-high   { background:#e0e5ec; color:#b91c1c; border:none; }

/* Alert boxes - 3D embossed */
.alert-sms, .alert-sms-2, .alert-sms-3, .alert-voice {
    background: #e0e5ec; border: none; border-radius: 16px; padding: 1.2rem 1.4rem; margin: .8rem 0; font-size: .9rem; line-height: 1.6;
    box-shadow: 6px 6px 12px rgba(163,177,198,0.5), -6px -6px 12px rgba(255,255,255,0.8);
}
.alert-sms { color: #1e40af; border-left: 6px solid #2563eb; }
.alert-sms-2 { color: #92400e; border-left: 6px solid #f59e0b; }
.alert-sms-3 { color: #991b1b; border-left: 6px solid #ef4444; }
.alert-voice { color: #5b21b6; border-left: 6px solid #7c3aed; }

/* 3D Savings Splitter */
.savings-split-card {
    background: #e0e5ec; border: none; border-radius: 20px; padding: 1.6rem 1.8rem; margin-bottom: 1.2rem;
    box-shadow: 8px 8px 16px rgba(163,177,198,0.5), -8px -8px 16px rgba(255,255,255,0.8), inset 2px 2px 4px rgba(255,255,255,0.5);
}
.split-bar { display:flex; border-radius:14px; overflow:hidden; height:32px; margin:1.2rem 0; box-shadow: inset 4px 4px 8px rgba(163,177,198,0.6), inset -4px -4px 8px rgba(255,255,255,0.8); background: #e0e5ec; border:none; padding:4px; gap:4px; }
.split-bar-buffer { background: linear-gradient(135deg, #3b82f6, #2563eb); border-radius:10px; display:flex; align-items:center; justify-content:center; color:#fff; font-size:.75rem; font-weight:800; box-shadow: 2px 2px 4px rgba(0,0,0,0.2); }
.split-bar-debt   { background: linear-gradient(135deg, #f59e0b, #d97706); border-radius:10px; display:flex; align-items:center; justify-content:center; color:#fff; font-size:.75rem; font-weight:800; box-shadow: 2px 2px 4px rgba(0,0,0,0.2); }
.split-bar-savings { background: linear-gradient(135deg, #22c55e, #16a34a); border-radius:10px; display:flex; align-items:center; justify-content:center; color:#fff; font-size:.75rem; font-weight:800; box-shadow: 2px 2px 4px rgba(0,0,0,0.2); }

.passive-badge {
    display:inline-block; background:#e0e5ec; border:none; border-radius:24px; padding:6px 20px; font-size:.8rem; font-weight:800; color:#166534; letter-spacing:.04em; margin-bottom:.8rem;
    box-shadow: 4px 4px 8px rgba(163,177,198,0.4), -4px -4px 8px rgba(255,255,255,0.8);
}

.rec-item, .warn-item, .habit-item {
    background: #e0e5ec; border: none; padding: 1rem 1.2rem; margin: .6rem 0; border-radius: 14px; font-size: .9rem; line-height: 1.65;
    box-shadow: 4px 4px 8px rgba(163,177,198,0.4), -4px -4px 8px rgba(255,255,255,0.8);
}
.rec-item { color: #1e40af; border-left: 5px solid #2563eb; }
.warn-item { color: #92400e; border-left: 5px solid #f59e0b; }
.habit-item{ color: #166534; border-left: 5px solid #22c55e; }

/* 3D Feature & Budget Cards */
.budget-card, .feature-card {
    background: #e0e5ec; border: none; border-radius: 20px; padding: 1.4rem; text-align: center; margin-bottom: 1rem;
    box-shadow: 8px 8px 16px rgba(163,177,198,0.5), -8px -8px 16px rgba(255,255,255,0.8); transition: all .2s; transform-style: preserve-3d;
}
.budget-card:hover, .feature-card:hover { transform: translateY(-4px) rotateX(3deg); box-shadow: 12px 12px 24px rgba(163,177,198,0.6), -12px -12px 24px rgba(255,255,255,0.9); }
.budget-card .bc-label { font-size:.7rem; font-weight:800; text-transform:uppercase; letter-spacing:.12em; color:#64748b; margin-bottom:.5rem; text-shadow:1px 1px 1px #fff; transform: translateZ(5px); }
.budget-card .bc-value { font-family:'DM Mono',monospace; font-size:1.4rem; font-weight:600; text-shadow:1px 1px 2px rgba(163,177,198,0.4); transform: translateZ(10px); }

/* Language icons 3D */
[data-testid="stSidebar"] .stButton > button {
    background: #e0e5ec !important; color: #2563eb !important; border: none !important; border-radius: 14px !important;
    font-size: 0.85rem !important; font-weight: 800 !important; padding: 0.5rem !important;
    box-shadow: 4px 4px 8px rgba(163,177,198,0.5), -4px -4px 8px rgba(255,255,255,0.8) !important;
}
[data-testid="stSidebar"] .stButton > button:hover { background: #e0e5ec !important; transform: translateY(-1px) !important; box-shadow: 5px 5px 10px rgba(163,177,198,0.6), -5px -5px 10px rgba(255,255,255,0.9) !important; }
[data-testid="stSidebar"] .stButton > button:active { box-shadow: inset 4px 4px 8px rgba(163,177,198,0.5), inset -4px -4px 8px rgba(255,255,255,0.8) !important; color: #1e40af !important; background: #e0e5ec !important; transform: translateY(1px) !important;}

/* Voice button 3D */
.voice-btn-wrap .stButton > button { 
    background: #e0e5ec !important; color: #7c3aed !important; 
    box-shadow: 6px 6px 12px rgba(163,177,198,0.6), -6px -6px 12px rgba(255,255,255,0.8) !important;
}
.voice-btn-wrap .stButton > button:active {
    box-shadow: inset 4px 4px 8px rgba(163,177,198,0.6), inset -4px -4px 8px rgba(255,255,255,0.8) !important;
}
}

</style>
""", unsafe_allow_html=True)

# ── Click-sound + Voice alert JavaScript ──
components.html("""
<script>
/* ── Web Audio click sound ───────────────────────────────── */
(function(){
    var pWin = window.parent;
    var doc = pWin.document;

    var ctx = null;
    function getCtx(){
        if(!ctx) ctx = new (pWin.AudioContext || pWin.webkitAudioContext)();
        return ctx;
    }
    var lastPlay = 0;
    function playClick(type){
        if (Date.now() - lastPlay < 150) return;
        lastPlay = Date.now();
        try{
            var c = getCtx();
            if(c.state === 'suspended') { c.resume(); }
            var osc = c.createOscillator();
            var gain = c.createGain();
            osc.connect(gain);
            gain.connect(c.destination);
            if(type === 'primary'){
                osc.frequency.setValueAtTime(880, c.currentTime);
                osc.frequency.exponentialRampToValueAtTime(440, c.currentTime + 0.08);
                gain.gain.setValueAtTime(0.18, c.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.001, c.currentTime + 0.12);
                osc.start(c.currentTime);
                osc.stop(c.currentTime + 0.12);
            } else if(type === 'tab'){
                osc.frequency.setValueAtTime(660, c.currentTime);
                osc.frequency.exponentialRampToValueAtTime(330, c.currentTime + 0.06);
                gain.gain.setValueAtTime(0.12, c.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.001, c.currentTime + 0.09);
                osc.start(c.currentTime);
                osc.stop(c.currentTime + 0.09);
            } else if(type === 'lang'){
                osc.type = 'sine';
                osc.frequency.setValueAtTime(1100, c.currentTime);
                osc.frequency.exponentialRampToValueAtTime(880, c.currentTime + 0.05);
                gain.gain.setValueAtTime(0.15, c.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.001, c.currentTime + 0.08);
                osc.start(c.currentTime);
                osc.stop(c.currentTime + 0.08);
            } else {
                osc.frequency.setValueAtTime(520, c.currentTime);
                gain.gain.setValueAtTime(0.10, c.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.001, c.currentTime + 0.07);
                osc.start(c.currentTime);
                osc.stop(c.currentTime + 0.07);
            }
        }catch(e){}
    }

    function attachGlobalSound() {
        if(pWin.__fdisSoundAttached) return;
        pWin.__fdisSoundAttached = true;
        
        function handleInteraction(e){
            var type = 'default';
            if(e.target && e.target.closest) {
                var btn = e.target.closest('button, [role="button"], [class*="Button"], [class*="btn"]');
                var inp = e.target.closest('input, textarea, select');
                var tab = e.target.closest('[role="tab"]');
                var lbl = e.target.closest('label, [class*="checkbox"], [class*="radio"]');
                
                if(btn && (btn.getAttribute('kind')==='primary' || btn.getAttribute('data-testid')==='baseButton-primary')) type = 'primary';
                else if(btn && e.target.closest('[data-testid="stSidebar"]')) type = 'lang';
                else if(tab) type = 'tab';
                else if(btn || inp || lbl) type = 'default'; 
                else return; 
            } else { return; }
            playClick(type);
        }

        doc.addEventListener('mousedown', handleInteraction, true);
        doc.addEventListener('touchstart', handleInteraction, {passive: true, capture: true});
        
        doc.addEventListener('keydown', function(e){
            if((e.key === 'Enter' || e.key === ' ') && e.target && e.target.tagName !== 'INPUT' && e.target.tagName !== 'TEXTAREA') {
                playClick('default');
            }
        }, true);
    }
    attachGlobalSound();
})();

/* ── Voice alert ──────────────────────────────────────────── */
/* ── Voice settings per language ── */
window.parent.__fdisVoiceSettings = {
    'en-IN': { rate: 0.92, pitch: 1.0, keywords: ['English', 'India', 'Heera', 'Ravi'] },
    'ta-IN': { rate: 0.88, pitch: 1.05, keywords: ['Tamil', 'Valluvar', 'ta-IN', 'ta_IN'] },
    'hi-IN': { rate: 0.90, pitch: 1.0,  keywords: ['Hindi', 'Hemant', 'Kalpana', 'hi-IN', 'hi_IN'] },
    'te-IN': { rate: 0.88, pitch: 1.05, keywords: ['Telugu', 'Chandra', 'te-IN', 'te_IN'] },
};

function _fdisGetVoice(voices, lang) {
    if (!voices || voices.length === 0) return null;
    // 1. Exact lang match
    var exact = voices.find(function(v) { return v.lang === lang; });
    if (exact) return exact;
    // 2. Language prefix match (e.g. 'ta' matches 'ta-IN')
    var prefix = lang.split('-')[0];
    var prefixMatch = voices.find(function(v) { return v.lang && v.lang.toLowerCase().startsWith(prefix); });
    if (prefixMatch) return prefixMatch;
    // 3. Name keyword match
    var settings = window.parent.__fdisVoiceSettings[lang] || {};
    var keywords = settings.keywords || [];
    var keyMatch = voices.find(function(v) {
        return keywords.some(function(kw) { return v.name && v.name.includes(kw); });
    });
    if (keyMatch) return keyMatch;
    // 4. Fallback: first available voice
    return voices[0];
}

window.parent.speakAlert = function(text) {
    var pWin = window.parent;
    if (!('speechSynthesis' in pWin)) {
        console.log('Voice alerts not supported in this browser.');
        return;
    }
    var lang = pWin.__fdisLang || 'en-IN';
    var settings = (pWin.__fdisVoiceSettings || {})[lang] || { rate: 0.92, pitch: 1.0 };

    function _speak() {
        pWin.speechSynthesis.cancel();
        var u = new pWin.SpeechSynthesisUtterance(text);
        u.lang   = lang;
        u.rate   = settings.rate;
        u.pitch  = settings.pitch;
        u.volume = 1.0;
        var voices = pWin.speechSynthesis.getVoices();
        var voice  = _fdisGetVoice(voices, lang);
        if (voice) u.voice = voice;
        pWin.speechSynthesis.speak(u);
    }

    // Voices may not be loaded yet — wait if needed
    var voices = pWin.speechSynthesis.getVoices();
    if (voices.length > 0) {
        _speak();
    } else {
        pWin.speechSynthesis.onvoiceschanged = function() {
            pWin.speechSynthesis.onvoiceschanged = null;
            _speak();
        };
    }
};

// Pre-load voices on startup
if (window.parent.speechSynthesis) {
    window.parent.speechSynthesis.getVoices();
    window.parent.addEventListener('load', function() { window.parent.speechSynthesis.getVoices(); });
}

/* ── Voice Assistant Input (Speech to Text) ───────────────── */
function addMic() {
    var pWin = window.parent;
    var doc = pWin.document;
    if (doc.getElementById('fdis-mic-btn')) return;
    
    // Find the Streamlit chat input text area
    var chatInput = doc.querySelector('[data-testid="stChatInputTextArea"]');
    if (!chatInput) return;
    
    var wrapper = chatInput.parentElement.parentElement;
    if (!wrapper) return;
    
    var btn = doc.createElement('button');
    btn.id = 'fdis-mic-btn';
    btn.innerHTML = '🎙️';
    btn.title = "Click to speak";
    btn.style.cssText = 'background:none; border:none; font-size:1.5rem; cursor:pointer; padding:0 12px; transition:0.2s; display:flex; align-items:center; justify-content:center;';
    
    btn.onmouseover = function() { btn.style.transform = 'scale(1.1)'; };
    btn.onmouseout = function() { btn.style.transform = 'scale(1)'; };
    
    btn.onclick = function() {
        var SpeechRecognition = pWin.SpeechRecognition || pWin.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            alert('Speech Recognition API is not supported in your browser.');
            return;
        }
        var rec = new SpeechRecognition();
        rec.lang = pWin.__fdisLang || 'en-IN';
        rec.interimResults = false;
        
        btn.innerHTML = '🔴';
        btn.style.color = '#ef4444';
        
        rec.onresult = function(e) {
            var text = e.results[0][0].transcript;
            var nativeSetter = Object.getOwnPropertyDescriptor(pWin.HTMLTextAreaElement.prototype, "value").set;
            nativeSetter.call(chatInput, text);
            chatInput.dispatchEvent(new Event('input', {bubbles: true}));
            
            // Auto submit
            setTimeout(function() {
                var sendBtn = doc.querySelector('[data-testid="stChatInputSubmitButton"]');
                if (sendBtn) sendBtn.click();
            }, 300);
        };
        
        rec.onend = function() {
            btn.innerHTML = '🎙️';
            btn.style.color = 'initial';
        };
        
        rec.start();
    };
    
    wrapper.insertBefore(btn, wrapper.firstChild);
}
setInterval(addMic, 1000);

</script>
""", height=0, width=0)

# ── Voice language setter ──
_LANG_BCP47 = {"en": "en-IN", "ta": "ta-IN", "hi": "hi-IN", "te": "te-IN"}
_voice_lang = _LANG_BCP47.get(st.session_state.get("lang", "en"), "en-IN")
components.html(f"<script>window.parent.__fdisLang = '{_voice_lang}';</script>", height=0, width=0)

# ── Plot theme ──
PLOT_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="DM Sans, sans-serif", color="#5a6e90"),
    margin=dict(l=20, r=20, t=46, b=20),
    title_font=dict(size=14, color="#31344b", family="DM Sans", weight="bold"),
    xaxis=dict(gridcolor="#c8d3e8", linecolor="#a3b1c6", tickcolor="#a3b1c6"),
    yaxis=dict(gridcolor="#c8d3e8", linecolor="#a3b1c6", tickcolor="#a3b1c6"),
    legend=dict(bgcolor="rgba(224,229,236,0.8)", font=dict(color="#31344b"),
                bordercolor="#c8d3e8", borderwidth=1),
)

# ─────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="sidebar-logo">
        <div class="sidebar-logo-title">FDIS</div>
        <div class="sidebar-logo-sub">Financial Decision Intelligence</div>
    </div>
    """, unsafe_allow_html=True)

    # ── Language selector ────────────────────────────────────────
    st.markdown(f'<p class="sb-section">{t("lang_label")}</p>', unsafe_allow_html=True)
    lang_cols = st.columns(4)
    _lang_map = [("🇬🇧", "en", "EN"), ("🇮🇳", "ta", "தமிழ்"), ("🇮🇳", "hi", "हिंदी"), ("🇮🇳", "te", "తెలుగు")]
    _cur_lang = st.session_state.get("lang", "en")
    for _col, (_flag, _code, _label) in zip(lang_cols, _lang_map):
        _active = "border:2px solid #4f7df3;background:#eff4ff;" if _cur_lang == _code else "border:2px solid #c8d3e8;background:#f5f7fc;"
        if _col.button(f"{_flag}\n{_label}", key=f"lang_{_code}", use_container_width=True,
                       help=f"Switch to {_label}"):
            st.session_state["lang"] = _code
            st.rerun()
    st.divider()

    st.markdown(f'<p class="sb-section">{t("core_financials")}</p>', unsafe_allow_html=True)
    income          = st.number_input(t("monthly_income"),   min_value=0, value=50000, step=1000)
    expenses        = st.number_input(t("monthly_expenses"), min_value=0, value=35000, step=500)
    debt            = st.number_input(t("total_debt"),       min_value=0, value=100000, step=5000)
    savings_balance = st.number_input(t("savings_balance"),  min_value=0, value=30000, step=1000)

    st.markdown(f'<p class="sb-section">{t("unpredictable_section")}</p>', unsafe_allow_html=True)
    unpredictable   = st.number_input(t("unpredictable_exp"), 0, value=0, step=500)
    use_savings_for_debt = st.checkbox(t("use_savings_debt"))

    st.divider()

    # ── CHANGE 4 — Expanded India-specific expense categories ──
    st.markdown(f'<p class="sb-section">{t("spending_breakdown")}</p>', unsafe_allow_html=True)
    groceries    = st.number_input(t("groceries"),     0, value=5000,  step=500)
    food         = st.number_input(t("food_dining"),   0, value=3000,  step=500)
    fuel         = st.number_input(t("fuel"),          0, value=3000,  step=500)
    electricity  = st.number_input(t("electricity"),   0, value=1500,  step=100)
    water        = st.number_input(t("water"),         0, value=300,   step=50)
    taxes        = st.number_input(t("taxes"),         0, value=2000,  step=500)
    school_fee   = st.number_input(t("school_fee"),    0, value=2000,  step=500)
    mobile       = st.number_input(t("mobile"),        0, value=500,   step=100)
    transport    = st.number_input(t("transport"),     0, value=2000,  step=500)
    entertainment= st.number_input(t("entertainment"), 0, value=2000,  step=500)
    shopping     = st.number_input(t("shopping"),      0, value=3000,  step=500)
    subscriptions= st.number_input(t("subscriptions"), 0, value=500,   step=100)

    st.divider()
    st.markdown(f'<p class="sb-section">{t("monthly_history")}</p>', unsafe_allow_html=True)
    st.caption(t("hist_caption"))
    hist_m1 = st.number_input("Month −5 spending (₹)", 0, value=40000, step=1000, key="h1")
    hist_m2 = st.number_input("Month −4 spending (₹)", 0, value=42000, step=1000, key="h2")
    hist_m3 = st.number_input("Month −3 spending (₹)", 0, value=65000, step=1000, key="h3")
    hist_m4 = st.number_input("Month −2 spending (₹)", 0, value=38000, step=1000, key="h4")
    hist_m5 = st.number_input("Month −1 spending (₹)", 0, value=30000, step=1000, key="h5")
    hist_m6 = st.number_input("This month spending (₹)",0, value=expenses, step=1000, key="h6")

    st.divider()
    st.markdown(f'<p class="sb-section">{t("your_skills")}</p>', unsafe_allow_html=True)
    skills_options  = ["coding","design","teaching","writing","speaking","student","marketing","data"]
    selected_skills = st.multiselect(t("select_skills"), skills_options, default=["coding","student"])

    st.divider()
    add_loan = st.checkbox(t("add_loan"))
    loans = []
    if add_loan:
        ln1 = st.text_input("Loan name", "Credit Card")
        la1 = st.number_input("Loan amount (₹)",   0, value=50000)
        li1 = st.number_input("Interest rate (%)", 0.0, 50.0, value=24.0)
        if la1 > 0:
            loans.append({"name": ln1, "amount": la1, "interest": li1})

    st.divider()
    if st.button(t("analyze_btn"), use_container_width=True):
        st.session_state["analyzed"] = True
    analyze_btn = st.session_state.get("analyzed", False)

    st.divider()
    st.markdown(f'<p class="sb-section">{t("alert_settings")}</p>', unsafe_allow_html=True)
    _default_phone = st.session_state.get("phone", "")
    alert_phone = st.text_input(
        t("mobile_alert"),
        value=_default_phone,
        placeholder="+919876543210",
        help="E.164 format. Indian 10-digit numbers accepted automatically.",
        key="alert_phone_input",
    )
    send_alerts_btn = st.button(
        t("send_alerts"),
        use_container_width=True,
        disabled=(not alert_phone),
        help="Sends SMS + voice call when spending fluctuations are detected",
    )

# ─────────────────────────────────────────────────
# Hero
# ─────────────────────────────────────────────────
st.markdown(f"""
<div class="fdis-hero">
    <div class="fdis-hero-title">{t("hero_title")}</div>
    <div class="fdis-hero-sub">{t("hero_sub")}</div>
</div>
""", unsafe_allow_html=True)

st.markdown('<div style="background:#e0e5ec; border:none; border-radius:20px; padding:1.4rem 1.8rem; margin-bottom:1.5rem; box-shadow: 8px 8px 16px rgba(163,177,198,0.5), -8px -8px 16px rgba(255,255,255,0.8);"><p style="font-weight:800; color:#31344b; margin-bottom:0.5rem; font-size:1.1rem; text-shadow: 1px 1px 1px #fff;">⭐ Rate your System Experience</p></div>', unsafe_allow_html=True)
c1, c2, c3 = st.columns([1, 2, 1])
with c2:
    rating = st.feedback("stars")
    if rating is not None:
        st.success(f"Thank you! We received your {rating + 1}-star feedback.")
st.markdown('<br>', unsafe_allow_html=True)

# ── Compute spending history + fluctuations here so Send Alerts
#    works even before Analyze is clicked ──────────────────────────
month_labels = ["5 Mo Ago","4 Mo Ago","3 Mo Ago","2 Mo Ago","Last Mo","This Mo"]
spending_history = {
    month_labels[0]: hist_m1,
    month_labels[1]: hist_m2,
    month_labels[2]: hist_m3,
    month_labels[3]: hist_m4,
    month_labels[4]: hist_m5,
    month_labels[5]: hist_m6,
}
fluctuation_flags = detect_fluctuation(spending_history, threshold=0.30)

# ── Handle Send Alerts BEFORE st.stop() so it always fires ───────
if send_alerts_btn:
    if not fluctuation_flags:
        st.sidebar.info("No spending fluctuations detected — no alerts needed.")
    elif not alert_phone:
        st.sidebar.warning("Enter a phone number in Alert Settings first.")
    else:
        all_sms   = []
        voice_msg = ""
        for flag in fluctuation_flags:
            msgs = build_alert_messages(flag)
            all_sms.extend(msgs[:3])
            voice_msg = msgs[3]

        with st.spinner("Sending alerts via Twilio…"):
            try:
                result = api.send_alerts(
                    id_token=st.session_state["id_token"],
                    to_number=alert_phone,
                    to_email=st.session_state.get("email", ""),
                    sms_messages=all_sms,
                    voice_message=voice_msg,
                )

                sms_count = len(result.get("sms", []))
                voice_ok  = result.get("voice") is not None
                errors    = result.get("errors", [])

                if sms_count > 0 or voice_ok:
                    parts = []
                    if sms_count:
                        parts.append(f"{sms_count} SMS sent")
                    if voice_ok:
                        parts.append("voice call initiated")
                    st.sidebar.success("✅ " + " · ".join(parts))

                if errors:
                    for err in errors:
                        st.sidebar.error(f"⚠️ {err}")

                if sms_count == 0 and not voice_ok:
                    st.sidebar.error("All alerts failed. Check errors above and your Twilio credentials.")

            except Exception as e:
                st.sidebar.error(f"Could not reach backend: {e}")

if not analyze_btn:
    c1, c2, c3 = st.columns(3)
    for col, icon, title_key, body, accent in [
        (c1,"📊","feat_analytics","Savings rate · Debt ratio · Expense ratio · Stress & health scores","#4f7df3"),
        (c2,"🤖","feat_ml","Random Forest classifies risk as Low / Medium / High with confidence %","#7c5cfc"),
        (c3,"🧠","feat_decision","Debt strategy · Expense cuts · Passive income · Budget · 90-day plan","#06b6d4"),
    ]:
        col.markdown(f"""
        <div class="feature-card" style="border-top:4px solid {accent};">
            <div style="font-size:1.5rem;margin-bottom:.65rem;">{icon}</div>
            <div style="font-weight:700;font-size:.96rem;color:#1a2035;margin-bottom:.4rem;">{t(title_key)}</div>
            <div style="font-size:.83rem;color:#6a7d9e;line-height:1.7;">{body}</div>
        </div>""", unsafe_allow_html=True)
    st.info(t("feat_enter_msg"))
    st.stop()

# ─────────────────────────────────────────────────
# Compute
# ─────────────────────────────────────────────────
spending_breakdown = dict(
    groceries=groceries,
    food=food,
    fuel=fuel,
    electricity=electricity,
    water=water,
    taxes=taxes,
    school_fee=school_fee,
    mobile=mobile,
    transport=transport,
    entertainment=entertainment,
    shopping=shopping,
    subscriptions=subscriptions,
)

savings_used = 0
expenses += unpredictable
if use_savings_for_debt and savings_balance > 0 and debt > 0:
    savings_used = min(savings_balance, debt)
    debt -= savings_used
    savings_balance -= savings_used

metrics     = calculate_metrics(income, expenses, debt, savings_balance)
risk_result = predict_risk(metrics)
report      = generate_decision_report(metrics, risk_result, spending_breakdown, selected_skills, loans)

# CHANGE 2 — savings splitter
savings_split = split_savings(metrics["monthly_savings"], debt)

# ── Auto-save financial data to Firestore ────────────────────────
try:
    api.save_financial_data(
        id_token=st.session_state["id_token"],
        data=dict(
            income=income, expenses=expenses, debt=debt,
            savings_balance=savings_balance,
            unpredictable_expenses=unpredictable,
            savings_used_for_debt=savings_used,
            spending_breakdown=spending_breakdown,
            spending_history=spending_history,
            selected_skills=selected_skills,
            loans=loans,
        )
    )
except Exception:
    pass  # silently skip if backend unavailable

_cls = {"Low Risk":"low","Medium Risk":"medium","High Risk":"high"}
def risk_badge(lbl):
    return f'<span class="pill pill-{_cls.get(lbl,"medium")}">{lbl}</span>'

# ─────────────────────────────────────────────────
# KPI Strip
# ─────────────────────────────────────────────────
k1,k2,k3,k4,k5 = st.columns(5)
def dc(c): return "normal" if c else "inverse"
k1.metric(t("monthly_savings_kpi"), f"₹{metrics['monthly_savings']:,.0f}")
k2.metric(t("savings_rate_kpi"),    f"{metrics['savings_rate']:.1f}%",
          "On target" if metrics["savings_rate"]>=20 else "Below 20%",
          delta_color=dc(metrics["savings_rate"]>=20))
k3.metric(t("debt_ratio_kpi"),      f"{metrics['debt_ratio']:.1f}%",
          "Comfortable" if metrics["debt_ratio"]<=20 else "High",
          delta_color=dc(metrics["debt_ratio"]<=20))
k4.metric(t("health_score_kpi"),    f"{metrics['financial_health_score']:.0f} / 100",
          "Strong" if metrics["financial_health_score"]>=70 else "Needs work",
          delta_color=dc(metrics["financial_health_score"]>=70))
k5.metric(t("stress_score_kpi"),    f"{metrics['financial_stress_score']:.0f} / 100",
          "Low" if metrics["financial_stress_score"]<=30 else "Elevated",
          delta_color=dc(metrics["financial_stress_score"]<=30))

# Fluctuation banner
if fluctuation_flags:
    latest = fluctuation_flags[-1]
    direction_icon = "📈" if latest["direction"]=="spike" else "📉"
    st.warning(
        f"{direction_icon} **Spending Fluctuation Detected!** "
        f"Spending {latest['direction']}d by **{abs(latest['change_pct']):.1f}%** "
        f"between {latest['prev_month']} (₹{latest['prev_amt']:,.0f}) → "
        f"{latest['month']} (₹{latest['curr_amt']:,.0f}). "
        f"See the **Alerts** tab for SMS + Voice alerts."
    )

st.divider()

# ─────────────────────────────────────────────────
# Risk + Gauge
# ─────────────────────────────────────────────────
col_r, col_g = st.columns(2)

with col_r:
    st.markdown(f"### {t('risk_level')} &nbsp; {risk_badge(report.risk_label)}", unsafe_allow_html=True)
    st.markdown(
        f"<span style='color:#8a9ab8;font-size:.85rem;'>ML confidence: "
        f"<b style='color:#4f7df3;'>{risk_result['confidence']*100:.1f}%</b></span>",
        unsafe_allow_html=True,
    )
    prob_df = pd.DataFrame({
        "Risk Level":  list(risk_result["probabilities"].keys()),
        "Probability": list(risk_result["probabilities"].values()),
    })
    bar_colors = ["#22c55e","#f59e0b","#ef4444"]
    fig_prob = go.Figure()
    for i, (_, row) in enumerate(prob_df.iterrows()):
        fig_prob.add_trace(go.Bar(
            x=[row["Risk Level"]], y=[row["Probability"]],
            marker_color=bar_colors[i],
            marker_line_color="#ffffff", marker_line_width=1.5,
            text=[f"{row['Probability']*100:.1f}%"],
            textposition="outside",
            textfont=dict(color="#1a2035", size=12, family="DM Mono"),
            name=row["Risk Level"],
        ))
    fig_prob.update_layout(**PLOT_LAYOUT, height=265,
                           title="Risk probability distribution",
                           showlegend=False, bargap=0.4)
    fig_prob.update_yaxes(tickformat=".0%", range=[0,1.25])
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    st.plotly_chart(fig_prob, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col_g:
    score = metrics["financial_health_score"]
    gc = "#22c55e" if score>=70 else "#f59e0b" if score>=40 else "#ef4444"
    fig_g = go.Figure(go.Indicator(
        mode="gauge+number", value=score,
        number={"font":{"size":40,"color":gc,"family":"DM Mono"}},
        title={"text":"Financial health score","font":{"size":13,"color":"#8a9ab8"}},
        gauge={
            "axis":{"range":[0,100],"tickcolor":"#c8d3e8",
                    "tickfont":{"color":"#8a9ab8"},"dtick":20},
            "bar":{"color":gc,"thickness":0.3},
            "bgcolor":"#f5f7fc","bordercolor":"#c8d3e8","borderwidth":2,
            "steps":[
                {"range":[0,40],"color":"#fee2e2"},
                {"range":[40,70],"color":"#fef9c3"},
                {"range":[70,100],"color":"#dcfce7"},
            ],
            "threshold":{"line":{"color":"#4f7df3","width":3},"thickness":0.8,"value":70},
        }
    ))
    fig_g.update_layout(**PLOT_LAYOUT, height=265)
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    st.plotly_chart(fig_g, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

st.divider()

# ─────────────────────────────────────────────────
# Tabs — 6 tabs now (new: Alerts + Smart Savings)
# ─────────────────────────────────────────────────
tab_ai, tab_alert, tab_savings, tab1, tab2, tab3, tab4, tab5 = st.tabs([
    t("tab_ai"),
    t("tab_alerts"),
    t("tab_savings"),
    t("tab_warnings"),
    t("tab_spending"),
    t("tab_debt"),
    t("tab_passive"),
    t("tab_habits"),
])

# ═══════════════════════════════════════════════
# TAB: SMART ALERTS (CHANGE 1)
# ═══════════════════════════════════════════════
with tab_alert:
    st.markdown(f'<div class="section-label">{t("spending_history_label")}</div>', unsafe_allow_html=True)

    # Bar chart with flagged months highlighted
    bar_cols  = []
    bar_lines = []
    amounts   = list(spending_history.values())
    labels    = list(spending_history.keys())
    flagged_months = {f["month"] for f in fluctuation_flags}

    for lbl, amt in zip(labels, amounts):
        if lbl in flagged_months:
            bar_cols.append("#ef4444")
            bar_lines.append("#b91c1c")
        else:
            bar_cols.append("#4f7df3")
            bar_lines.append("#3a68d8")

    fig_hist = go.Figure(go.Bar(
        x=labels, y=amounts,
        marker_color=bar_cols,
        marker_line_color=bar_lines,
        marker_line_width=2,
        text=[f"₹{v:,.0f}" for v in amounts],
        textposition="outside",
        textfont=dict(color="#1a2035", size=11, family="DM Mono"),
    ))
    fig_hist.update_layout(
        **PLOT_LAYOUT, height=290,
        title="6-month spending history (🔴 = fluctuation flagged)",
        yaxis_tickprefix="₹", yaxis_tickformat=",",
        showlegend=False,
    )
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    st.plotly_chart(fig_hist, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    if not fluctuation_flags:
        st.success("✅ No significant spending fluctuations detected. Your spending is stable.")
    else:
        st.markdown(f'<div class="section-label">⚡ {len(fluctuation_flags)} Fluctuation(s) Detected — Alert Sequence</div>', unsafe_allow_html=True)
        for i, flag in enumerate(fluctuation_flags):
            alerts = build_alert_messages(flag)
            st.markdown(f"""
            <div class="kpi-card" style="border-top:3px solid #ef4444;">
                <div style="font-size:.65rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#8a9ab8;margin-bottom:.5rem;">
                    Fluctuation #{i+1} — {flag['prev_month']} → {flag['month']}
                </div>
                <div style="font-family:'DM Mono',monospace;font-size:1.1rem;font-weight:500;color:{'#ef4444' if flag['direction']=='spike' else '#f59e0b'};">
                    {'📈 Spending Spike' if flag['direction']=='spike' else '📉 Spending Drop'}
                    &nbsp; {abs(flag['change_pct']):.1f}% change
                </div>
                <div style="font-size:.83rem;color:#6a7d9e;margin-top:.3rem;">
                    ₹{flag['prev_amt']:,.0f} → ₹{flag['curr_amt']:,.0f}
                    &nbsp;·&nbsp; {'↑' if flag['direction']=='spike' else '↓'} ₹{abs(flag['curr_amt']-flag['prev_amt']):,.0f}
                </div>
            </div>
            """, unsafe_allow_html=True)

            # SMS 1
            st.markdown(f'<div class="alert-sms">📱 <b>SMS Alert 1/3</b><br>{alerts[0]}</div>', unsafe_allow_html=True)
            # SMS 2
            st.markdown(f'<div class="alert-sms-2">📱 <b>SMS Alert 2/3</b><br>{alerts[1]}</div>', unsafe_allow_html=True)
            # SMS 3
            st.markdown(f'<div class="alert-sms-3">🚨 <b>SMS Alert 3/3</b><br>{alerts[2]}</div>', unsafe_allow_html=True)
            # Voice Alert
            voice_text_escaped = alerts[3].replace("'", "\\'").replace('"', '\\"')
            st.markdown(f"""
            <div class="alert-voice">
                🔊 <b>Voice Alert 4/4 (Auto-plays)</b><br>
                {alerts[3]}
                <br><br>
                <button onclick="window.parent.speakAlert('{voice_text_escaped}')"
                    style="background:#e0e5ec;color:#7c3aed;
                           border:none;border-radius:12px;padding:10px 24px;font-size:.85rem;
                           font-weight:800;cursor:pointer;letter-spacing:.04em;
                           box-shadow: 6px 6px 12px rgba(163,177,198,0.5), -6px -6px 12px rgba(255,255,255,0.8);">
                    🔊 Play Voice Alert
                </button>
            </div>
            """, unsafe_allow_html=True)

    st.markdown(f'<div class="section-label">{t("detection_logic")}</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="kpi-card">
        <div style="font-size:.85rem;color:#3d4f6e;line-height:1.75;">
            <b style="color:#1a2035;">How fluctuation detection works:</b><br>
            The system compares each month's spending to the previous month.
            If the change exceeds <b style="color:#4f7df3;">±30%</b>, it is flagged as a fluctuation.<br><br>
            Formula: &nbsp;<code style="background:#eef1f8;padding:2px 8px;border-radius:6px;">
            change% = (current − previous) / previous × 100</code><br><br>
            • Change > +30% → <b style="color:#ef4444;">Spending Spike Alert</b><br>
            • Change < −30% → <b style="color:#f59e0b;">Spending Drop Alert</b><br>
            • 3 escalating SMS alerts are triggered, followed by a Voice alert on the 4th notification.
        </div>
    </div>
    """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════
# TAB: SMART SAVINGS SPLITTER (CHANGE 2)
# ═══════════════════════════════════════════════
with tab_savings:
    ms = metrics["monthly_savings"]

    st.markdown(f'<div class="section-label">{t("smart_savings_alloc")}</div>', unsafe_allow_html=True)

    if ms <= 0:
        st.warning("⚠️ No savings available this month. Reduce expenses to activate the smart splitter.")
    else:
        buf  = savings_split["buffer"]
        dp   = savings_split["debt_payment"]
        clrd = savings_split["debt_cleared"]
        xtra = savings_split["extra_savings"]

        if clrd and debt <= 0:
            # Debt cleared state
            st.success("🎉 **Debt Cleared!** The 33% that was going to debt settlement is now automatically redirected to your savings!")
            st.markdown(f"""
            <div class="kpi-card" style="border-top:4px solid #22c55e;">
                <div style="font-size:.65rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#8a9ab8;margin-bottom:.8rem;">
                    Savings Allocation — Debt-Free Mode 🎉
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-bottom:1rem;">
                    <div style="background:#f0fdf6;border:2px solid #86efac;border-radius:12px;padding:1rem;text-align:center;">
                        <div style="font-size:.65rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#166534;margin-bottom:.4rem;">Emergency Buffer (67%)</div>
                        <div style="font-family:'DM Mono',monospace;font-size:1.4rem;color:#166534;">₹{buf:,.0f}</div>
                    </div>
                    <div style="background:#f0fdf6;border:2px solid #86efac;border-radius:12px;padding:1rem;text-align:center;">
                        <div style="font-size:.65rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#166534;margin-bottom:.4rem;">Redirected to Savings (33%)</div>
                        <div style="font-family:'DM Mono',monospace;font-size:1.4rem;color:#22c55e;">₹{xtra:,.0f}</div>
                    </div>
                </div>
                <div style="font-size:.85rem;color:#166534;">✅ Total monthly savings now: <b>₹{ms:,.0f}</b></div>
            </div>
            """, unsafe_allow_html=True)
            voice_msg = (f"Congratulations! Your debt has been fully cleared. "
                         f"The {dp:,.0f} rupees that was being used for debt settlement "
                         f"is now automatically added to your savings every month. "
                         f"Your total monthly savings is now {ms:,.0f} rupees. "
                         f"Well done on your financial discipline!")
        else:
            # Active split
            st.markdown(f"""
            <div class="kpi-card" style="border-top:4px solid #4f7df3;">
                <div style="font-size:.65rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#8a9ab8;margin-bottom:.8rem;">
                    Monthly Savings Split — ₹{ms:,.0f} Total
                </div>
                <div class="split-bar">
                    <div class="split-bar-buffer" style="width:67%;">67% Buffer</div>
                    <div class="split-bar-debt"   style="width:33%;">33% Debt</div>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-top:1rem;">
                    <div style="background:#eff4ff;border:2px solid #b0c4f8;border-radius:12px;padding:1rem;text-align:center;">
                        <div style="font-size:.65rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#3563e9;margin-bottom:.4rem;">🛡 Unpredictable Expenses Buffer</div>
                        <div style="font-family:'DM Mono',monospace;font-size:1.5rem;color:#4f7df3;">₹{buf:,.0f}</div>
                        <div style="font-size:.75rem;color:#6a7d9e;margin-top:.3rem;">67% of savings · Emergency fund</div>
                    </div>
                    <div style="background:#fffbeb;border:2px solid #fde68a;border-radius:12px;padding:1rem;text-align:center;">
                        <div style="font-size:.65rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#92600a;margin-bottom:.4rem;">💳 Debt Settlement</div>
                        <div style="font-family:'DM Mono',monospace;font-size:1.5rem;color:#f59e0b;">₹{dp:,.0f}</div>
                        <div style="font-size:.75rem;color:#6a7d9e;margin-top:.3rem;">33% of savings · Reduces debt faster</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Debt payoff with smart split vs without
            if debt > 0 and dp > 0:
                months_with_split    = math.ceil(debt / dp)
                months_without_split = math.ceil(debt / max(metrics["monthly_savings"] * 0.33, 1))
                # Build payoff trajectory
                traj_smart = []
                rem = float(debt)
                for m in range(1, months_with_split + 2):
                    rem = max(rem - dp, 0)
                    traj_smart.append(rem)
                    if rem == 0:
                        break

                fig_split = go.Figure()
                fig_split.add_trace(go.Scatter(
                    x=list(range(len(traj_smart))),
                    y=traj_smart,
                    mode="lines+markers",
                    fill="tozeroy",
                    line=dict(color="#22c55e", width=2.5),
                    fillcolor="rgba(34,197,94,.07)",
                    marker=dict(size=5, color="#22c55e"),
                    name="With Smart Split",
                ))
                fig_split.update_layout(
                    **PLOT_LAYOUT, height=260,
                    title="Debt payoff with smart savings split",
                    xaxis_title="Month", yaxis_title="Remaining Debt (₹)",
                    yaxis_tickprefix="₹", yaxis_tickformat=",",
                )
                st.markdown('<div class="chart-card">', unsafe_allow_html=True)
                st.plotly_chart(fig_split, use_container_width=True)
                st.markdown('</div>', unsafe_allow_html=True)

                col_a, col_b = st.columns(2)
                col_a.metric("Debt-Free In (Smart Split)", f"{months_with_split} months",
                             f"₹{dp:,.0f}/month to debt")
                col_b.metric("Remaining Debt", f"₹{debt:,.0f}",
                             "Clearing with 33% of savings")

            voice_msg = (f"Smart savings alert. Your monthly savings of {ms:,.0f} rupees "
                         f"has been automatically split. {buf:,.0f} rupees, which is 67 percent, "
                         f"is set aside as your unpredictable expenses buffer for emergencies. "
                         f"{dp:,.0f} rupees, which is 33 percent, is allocated to debt settlement "
                         f"to reduce your loan duration. Once your debt is cleared, "
                         f"this amount will be automatically redirected to your savings.")

        # Voice notification
        voice_escaped = voice_msg.replace("'", "\\'").replace('"', '\\"')
        st.markdown(f"""
        <div class="alert-voice" style="margin-top:1rem;">
            🔊 <b>Smart Savings Voice Notification</b><br>
            {voice_msg}
            <br><br>
            <button onclick="window.parent.speakAlert('{voice_escaped}')"
                style="background:#e0e5ec;color:#7c3aed;
                       border:none;border-radius:12px;padding:10px 24px;font-size:.85rem;
                       font-weight:800;cursor:pointer;letter-spacing:.04em;
                       box-shadow: 6px 6px 12px rgba(163,177,198,0.5), -6px -6px 12px rgba(255,255,255,0.8);">
                🔊 Play Voice Notification
            </button>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="kpi-card" style="margin-top:1rem;">
            <div style="font-size:.85rem;color:#3d4f6e;line-height:1.75;">
                <b style="color:#1a2035;">How the Smart Splitter works:</b><br>
                • <b style="color:#4f7df3;">67%</b> of monthly savings → Unpredictable expenses buffer (emergency fund)<br>
                • <b style="color:#f59e0b;">33%</b> of monthly savings → Debt / loan settlement every month<br>
                • When debt reaches ₹0, the 33% is <b style="color:#22c55e;">automatically redirected to savings</b><br>
                • A voice + SMS notification is fired when debt is cleared
            </div>
        </div>
        """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════
# TAB: WARNINGS & RECS
# ═══════════════════════════════════════════════
with tab1:
    wc, rc = st.columns(2)
    with wc:
        st.markdown(f'<div class="section-label">{t("warnings_detected")}</div>', unsafe_allow_html=True)
        for w in report.warnings:
            st.markdown(f'<div class="warn-item">{w}</div>', unsafe_allow_html=True)
    with rc:
        st.markdown(f'<div class="section-label">{t("recommendations")}</div>', unsafe_allow_html=True)
        for r in report.recommendations:
            st.markdown(f'<div class="rec-item">{r}</div>', unsafe_allow_html=True)

    st.markdown(f'<div class="section-label">{t("benchmarks")}</div>', unsafe_allow_html=True)
    df_bench = pd.DataFrame({
        "Metric":     ["Savings Rate","Expense Ratio","Debt-to-Income","Emergency Fund"],
        "Your Value": [f"{metrics['savings_rate']}%",f"{metrics['expense_ratio']}%",
                       f"{metrics['debt_ratio']}%",f"{metrics['liquid_months']} mo"],
        "Benchmark":  ["≥ 20%","≤ 70%","≤ 20%","≥ 3 months"],
        "Status": [
            "✅ Good" if metrics["savings_rate"] >=20 else "⚠ Low",
            "✅ Good" if metrics["expense_ratio"]<=70 else "⚠ High",
            "✅ Good" if metrics["debt_ratio"]   <=20 else "⚠ High",
            "✅ Good" if metrics["liquid_months"]>=3  else "⚠ Low",
        ],
    })
    st.dataframe(df_bench, use_container_width=True, hide_index=True)

# ═══════════════════════════════════════════════
# TAB: SPENDING ANALYSIS (CHANGE 4 — new categories)
# ═══════════════════════════════════════════════
with tab2:
    sv = {k: v for k, v in spending_breakdown.items() if v > 0}
    if sv:
        # Friendly labels
        label_map = {
            "groceries":    "Groceries & HH",
            "food":         "Food & Dining",
            "fuel":         "Oil/Gas/Petroleum",
            "electricity":  "Electricity",
            "water":        "Water Bill",
            "taxes":        "Taxes",
            "school_fee":   "School/College Fee",
            "mobile":       "Mobile Recharge",
            "transport":    "Transport",
            "entertainment":"Entertainment",
            "shopping":     "Shopping",
            "subscriptions":"Subscriptions",
        }
        pie_labels = [label_map.get(k, k.capitalize()) for k in sv]
        pie_values = list(sv.values())
        pie_colors = ["#4f7df3","#7c5cfc","#06b6d4","#f59e0b","#22c55e",
                      "#f43f5e","#8b5cf6","#0ea5e9","#14b8a6","#a3e635",
                      "#fb923c","#e879f9"]

        pc, bc = st.columns(2)
        with pc:
            fig_pie = go.Figure(go.Pie(
                labels=pie_labels, values=pie_values,
                hole=0.55,
                marker=dict(colors=pie_colors[:len(sv)],
                            line=dict(color="#ffffff", width=2.5)),
                textfont=dict(color="#1a2035", size=11),
            ))
            fig_pie.update_layout(**PLOT_LAYOUT, height=340, title=t("spending_by_cat"))
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(fig_pie, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        with bc:
            needs_total   = groceries + fuel + electricity + water + taxes + school_fee + mobile + transport
            wants_total   = entertainment + shopping + subscriptions + food
            cats    = ["Needs","Wants","Savings"]
            targets = [income*0.50, income*0.30, income*0.20]
            actuals = [needs_total, wants_total, metrics["monthly_savings"]]
            fig_comp = go.Figure()
            fig_comp.add_trace(go.Bar(
                name="Target (50/30/20)", x=cats, y=targets,
                marker_color="#dde5f0", marker_line_color="#c8d3e8", marker_line_width=1.5,
                text=[f"₹{v:,.0f}" for v in targets], textposition="outside",
                textfont=dict(color="#8a9ab8", size=11),
            ))
            fig_comp.add_trace(go.Bar(
                name="Actual", x=cats, y=actuals,
                marker_color="#4f7df3", marker_line_color="#3a68d8", marker_line_width=1.5,
                text=[f"₹{v:,.0f}" for v in actuals], textposition="outside",
                textfont=dict(color="#1a2035", size=11),
            ))
            fig_comp.update_layout(
                **PLOT_LAYOUT, height=340, barmode="group",
                title="Actual vs 50/30/20 rule",
                yaxis_tickprefix="₹", yaxis_tickformat=",",
            )
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            st.plotly_chart(fig_comp, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown(f'<div class="section-label">{t("expense_cuts")}</div>', unsafe_allow_html=True)
        for s in report.expense_cuts:
            st.markdown(f'<div class="rec-item">{s}</div>', unsafe_allow_html=True)
    else:
        st.info("Enter your spending breakdown in the sidebar to see analysis here.")

# ═══════════════════════════════════════════════
# TAB: DEBT PLAN
# ═══════════════════════════════════════════════
with tab3:
    if savings_used > 0:
        st.info(t("savings_debt_info").replace("{amt}", f"{savings_used:,.0f}"))

    dp_obj = report.debt_strategy
    sc = "#22c55e" if "No Debt" in dp_obj.strategy else "#4f7df3"
    st.markdown(f"""
    <div class="kpi-card" style="border-left:4px solid {sc};border-top:3px solid {sc};">
        <div style="font-size:.65rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;
                    color:#8a9ab8;margin-bottom:.5rem;">Recommended Strategy</div>
        <div style="font-family:'DM Mono',monospace;font-size:1.4rem;font-weight:500;
                    color:{sc};margin-bottom:.45rem;">{dp_obj.strategy}</div>
        <div style="font-size:.86rem;color:#5a6e90;line-height:1.6;">{dp_obj.reason}</div>
    </div>""", unsafe_allow_html=True)

    if dp_obj.monthly_steps:
        if report.estimated_debt_free_months > 0:
            yrs = report.estimated_debt_free_months // 12
            mos = report.estimated_debt_free_months % 12
            label = f"{yrs} yr {mos} mo" if yrs else f"{mos} months"
            st.success(f"🏁  Estimated debt-free in **{label}** ({report.estimated_debt_free_months} total months)")

        plan_df = pd.DataFrame(dp_obj.monthly_steps)
        fig_debt = go.Figure()
        fig_debt.add_trace(go.Scatter(
            x=plan_df["month"], y=plan_df["remaining"],
            mode="lines", fill="tozeroy",
            line=dict(color="#f59e0b", width=2.5),
            fillcolor="rgba(245,158,11,.07)",
            name="Remaining",
        ))
        fig_debt.update_layout(
            **PLOT_LAYOUT, height=285,
            title="Debt payoff trajectory",
            xaxis_title="Month", yaxis_title="Remaining (₹)",
            yaxis_tickprefix="₹", yaxis_tickformat=",",
        )
        st.markdown('<div class="chart-card">', unsafe_allow_html=True)
        st.plotly_chart(fig_debt, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown(f'<div class="section-label">{t("monthly_schedule")}</div>', unsafe_allow_html=True)
        disp = plan_df.head(12).copy()
        disp.columns = ["Month","Payment (₹)","Remaining Debt (₹)"]
        disp["Payment (₹)"]        = disp["Payment (₹)"].apply(lambda x: f"₹{x:,.0f}")
        disp["Remaining Debt (₹)"] = disp["Remaining Debt (₹)"].apply(lambda x: f"₹{x:,.0f}")
        st.dataframe(disp, use_container_width=True, hide_index=True)
    else:
        st.success("🎉  No debt! Channel your surplus into index funds or SIPs.")

# ═══════════════════════════════════════════════
# TAB: PASSIVE INCOME & BUDGET (CHANGE 3 — renamed)
# ═══════════════════════════════════════════════
with tab4:
    # CHANGE 3 — "Side Income" is now "Passive Income" everywhere
    st.markdown(f'<div class="passive-badge">{t("passive_income")}</div>', unsafe_allow_html=True)

    si, bud = st.columns(2)
    with si:
        st.markdown(f'<div class="section-label">{t("passive_streams")}</div>', unsafe_allow_html=True)
        for tip in report.side_income_tips:
            st.markdown(f'<div class="rec-item">{tip}</div>', unsafe_allow_html=True)
    with bud:
        st.markdown(f'<div class="section-label">{t("budget_rule")}</div>', unsafe_allow_html=True)
        bcolors = ["#4f7df3","#7c5cfc","#22c55e"]
        for (cat, amt), color in zip(report.budget_plan.items(), bcolors):
            st.markdown(f"""
            <div class="budget-card" style="border-top:3px solid {color};">
                <div class="bc-label">{cat}</div>
                <div class="bc-value" style="color:{color};">₹{amt:,.0f}</div>
            </div>""", unsafe_allow_html=True)

        fig_bud = go.Figure(go.Pie(
            labels=list(report.budget_plan.keys()),
            values=list(report.budget_plan.values()),
            hole=0.62,
            marker=dict(colors=bcolors, line=dict(color="#ffffff", width=2.5)),
            textfont=dict(color="#1a2035", size=11),
        ))
        fig_bud.update_layout(**PLOT_LAYOUT, height=230, showlegend=False, title="Budget allocation")
        st.markdown('<div class="chart-card">', unsafe_allow_html=True)
        st.plotly_chart(fig_bud, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════
# TAB: 90-DAY HABITS
# ═══════════════════════════════════════════════
with tab5:
    st.markdown(f"""
    <div class="kpi-card" style="border-left:4px solid #22c55e;border-top:3px solid #22c55e;margin-bottom:1.2rem;">
        <div style="font-size:1.05rem;font-weight:700;color:#1a2035;margin-bottom:.35rem;">{t("habits_title")}</div>
        <div style="font-size:.86rem;color:#5a6e90;line-height:1.7;">
            {t("habits_sub")}
        </div>
    </div>""", unsafe_allow_html=True)
    for h in report.habits_plan:
        st.markdown(f'<div class="habit-item">{h}</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════
# TAB: AI COPILOT (CHATBOT)
# ═══════════════════════════════════════════════
with tab_ai:
    col_ai_title, col_ai_toggle = st.columns([3, 1])
    with col_ai_title:
        st.markdown(f'<div class="section-label">FDIS AI Voice Copilot</div>', unsafe_allow_html=True)
    with col_ai_toggle:
        st.toggle("🔊 Auto-speak AI Responses", value=True, key="ai_voice_toggle")

    # ── Voice Test Panel ────────────────────────────────────────────────────
    _cur_lang = st.session_state.get("lang", "en")
    _voice_samples = {
        "en": ("en-IN", "Hello! I am your FDIS AI Financial Copilot. Ask me about your debt, savings, spending, or risk score!"),
        "ta": ("ta-IN", "வணக்கம்! நான் உங்கள் FDIS நிதி உதவியாளர். கடன், சேமிப்பு, செலவு அல்லது ரிஸ்க் பற்றி என்னிடம் கேளுங்கள்!"),
        "hi": ("hi-IN", "नमस्ते! मैं आपका FDIS वित्तीय सहायक हूँ। कर्ज, बचत, खर्च या जोखिम के बारे में मुझसे पूछें!"),
        "te": ("te-IN", "నమస్కారం! నేను మీ FDIS ఆర్థిక సహాయకుడిని. అప్పు, పొదుపు, ఖర్చులు లేదా రిస్క్ గురించి నన్ను అడగండి!"),
    }
    _lang_names = {"en": "🇬🇧 English", "ta": "🇮🇳 Tamil", "hi": "🇮🇳 Hindi", "te": "🇮🇳 Telugu"}
    _bcp47, _sample_text = _voice_samples.get(_cur_lang, _voice_samples["en"])
    _sample_escaped = _sample_text.replace("'", "\\'").replace('"', '\\"'  )

    st.markdown('''
    <div style="background:#e0e5ec;border-radius:18px;padding:1.2rem 1.6rem;margin-bottom:1.2rem;
                box-shadow:6px 6px 12px rgba(163,177,198,.4),-6px -6px 12px rgba(255,255,255,.8);">
      <div style="font-size:.7rem;font-weight:800;text-transform:uppercase;letter-spacing:.12em;
                  color:#5a6e90;margin-bottom:.8rem;text-shadow:1px 1px 1px #fff;">
        🔊 Voice Test — All Languages
      </div>
      <div style="display:flex;gap:.7rem;flex-wrap:wrap;margin-bottom:.8rem;">''', unsafe_allow_html=True)

    # 4 test buttons — one per language
    _vcols = st.columns(4)
    _all_samples = [
        ("en", "🇬🇧 English", "en-IN", "Hello! I am your FDIS AI Financial Copilot. Ask me about your debt, savings, spending, or risk score!"),
        ("ta", "🇮🇳 Tamil",   "ta-IN", "வணக்கம்! நான் உங்கள் FDIS நிதி உதவியாளர். கடன், சேமிப்பு, செலவு அல்லது ரிஸ்க் பற்றி கேளுங்கள்!"),
        ("hi", "🇮🇳 Hindi",   "hi-IN", "नमस्ते! मैं आपका FDIS वित्तीय सहायक हूँ। कर्ज, बचत, खर्च या जोखिम के बारे में पूछें!"),
        ("te", "🇮🇳 Telugu",  "te-IN", "నమస్కారం! నేను మీ FDIS ఆర్థిక సహాయకుడిని. అప్పు, పొదుపు, ఖర్చులు లేదా రిస్క్ గురించి అడగండి!"),
    ]
    for _vc, (_lcode, _lname, _lbcp, _ltext) in zip(_vcols, _all_samples):
        _ltext_esc = _ltext.replace("'","\\'").replace('"','\\"'  )
        _is_active = _cur_lang == _lcode
        _border = "border:2px solid #4f7df3;" if _is_active else "border:2px solid #c8d3e8;"
        _vc.markdown(f'''
        <button onclick="(function(){{
            var pWin=window.parent;
            if(!pWin.speechSynthesis) return;
            pWin.speechSynthesis.cancel();
            var u=new pWin.SpeechSynthesisUtterance(\'{_ltext_esc}\');
            u.lang=\'{_lbcp}\'; u.rate=0.90; u.pitch=1.0; u.volume=1.0;
            var voices=pWin.speechSynthesis.getVoices();
            var v=voices.find(function(x){{return x.lang===\'{_lbcp}\';}})
               ||voices.find(function(x){{return x.lang.startsWith(\'{_lbcp.split("-")[0]}\');}})
               ||voices.find(function(x){{return x.lang.includes(\'-IN\');}})
               ||voices[0];
            if(v) u.voice=v;
            pWin.speechSynthesis.speak(u);
        }})();"
        style="width:100%;padding:.7rem .5rem;background:#e0e5ec;{_border}border-radius:12px;
               font-size:.82rem;font-weight:800;color:#2563eb;cursor:pointer;
               box-shadow:4px 4px 8px rgba(163,177,198,.5),-4px -4px 8px rgba(255,255,255,.8);">
            {_lname}
        </button>''', unsafe_allow_html=True)

    st.markdown('''
    <div style="font-size:.75rem;color:#8a9ab8;margin-top:.5rem;">
        ⚠️ Voice availability depends on your OS. Windows: <b>Settings → Time &amp; Language → Speech</b> to install voices.
        Chrome/Edge supports the most voices.
    </div></div>''', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Voice Picker via JS (lists available voices) ─────────────────────────
    components.html(f"""
    <div style="background:#e0e5ec;border-radius:14px;padding:.9rem 1.2rem;margin-bottom:.8rem;
                box-shadow:4px 4px 8px rgba(163,177,198,.4),-4px -4px 8px rgba(255,255,255,.8);">
        <div style="font-size:.68rem;font-weight:800;text-transform:uppercase;letter-spacing:.1em;
                    color:#5a6e90;margin-bottom:.5rem;">Available Voices on This Device</div>
        <select id="fdis-voice-picker"
            style="width:100%;background:#e0e5ec;border:none;border-radius:10px;padding:.5rem .8rem;
                   font-size:.85rem;color:#31344b;font-family:DM Sans,sans-serif;font-weight:600;
                   box-shadow:inset 3px 3px 6px rgba(163,177,198,.5),inset -3px -3px 6px rgba(255,255,255,.8);">
            <option>Loading voices...</option>
        </select>
        <button onclick="(function(){{
                var sel=document.getElementById('fdis-voice-picker');
                var idx=sel.selectedIndex;
                var pWin=window.parent;
                if(!pWin.speechSynthesis)return;
                var voices=pWin.speechSynthesis.getVoices();
                if(!voices[idx])return;
                pWin.speechSynthesis.cancel();
                var u=new pWin.SpeechSynthesisUtterance('{_sample_escaped}');
                u.lang=voices[idx].lang; u.rate=0.90; u.pitch=1.0; u.volume=1.0;
                u.voice=voices[idx];
                pWin.speechSynthesis.speak(u);
            }})();"
            style="margin-top:.5rem;width:100%;padding:.5rem;background:#e0e5ec;border:none;border-radius:10px;
                   font-size:.8rem;font-weight:800;color:#7c3aed;cursor:pointer;
                   box-shadow:4px 4px 8px rgba(163,177,198,.4),-4px -4px 8px rgba(255,255,255,.8);">
            ▶ Test Selected Voice
        </button>
    </div>
    <script>
    (function(){{
        var pWin=window.parent;
        var sel=document.getElementById('fdis-voice-picker');
        function populateVoices(){{
            var voices=pWin.speechSynthesis.getVoices();
            if(!voices||voices.length===0)return;
            sel.innerHTML='';
            voices.forEach(function(v,i){{
                var opt=document.createElement('option');
                opt.value=i;
                opt.text=v.name+' ('+v.lang+')';
                sel.appendChild(opt);
            }});
            // Pre-select best match for current lang
            var targetLang='{_bcp47}';
            var best=voices.findIndex(function(v){{return v.lang===targetLang;}});
            if(best<0) best=voices.findIndex(function(v){{return v.lang.startsWith(targetLang.split('-')[0]);}});
            if(best>=0) sel.selectedIndex=best;
        }}
        populateVoices();
        pWin.speechSynthesis.onvoiceschanged=populateVoices;
    }})();
    </script>
    """, height=130)

    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hello! I am your AI Financial Copilot. I analyze your FDIS dashboard data in real-time. Feel free to ask me questions about your **debt**, **spending**, **savings limits**, or **risk health**!"}
        ]

    # Render previous messages into container using modern Streamlit chat widget
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"], avatar="🤖" if msg["role"] == "assistant" else "👤"):
                st.markdown(msg["content"])

    # Chat Input block
    if prompt := st.chat_input("Ask a question or click the 🎙️ button to speak..."):
        # Append and display user input
        st.session_state.messages.append({"role": "user", "content": prompt})
        with chat_container:
            with st.chat_message("user", avatar="👤"):
                st.markdown(prompt)

        # Generate intelligent mock context response
        import time
        with chat_container:
            with st.chat_message("assistant", avatar="🤖"):
                with st.spinner("Analyzing your dashboard data..."):
                    time.sleep(1.0)
                
                # Multilingual AI response engine
                _ai_lang = st.session_state.get("lang", "en")
                p = prompt.lower()
                ans = ""
                _mc = max(spending_breakdown, key=spending_breakdown.get) if spending_breakdown else "groceries"
                _mc_name = _mc.replace('_', ' ').title()
                _tip = report.side_income_tips[0] if getattr(report, 'side_income_tips', None) else 'Start a side hustle'

                _debt_kws  = ['debt','loan','clear','கடன்','கடன்','అప్పు','రుణం','कर्ज','ठ़ण','ऋण']
                _save_kws  = ['save','savings','buffer','emergency','சேமிப்பு','பெட்டுபு','ಪొదుపు','बचत']
                _spend_kws = ['spend','expense','breakdown','category','செலவு','கெலவு','ఖర్చు','खर्च']
                _risk_kws  = ['risk','health','score','stress','ரிஸ்க்','రిస్క్','जोखिम']
                _inc_kws   = ['income','salary','passive','வருமானம்','ఆదాయం','आय']
                _hi_kws    = ['hello','hi','வணக்கம்','నమస్కారం','नमस्ते']

                if any(kw in p for kw in _debt_kws):
                    ans = {
                        "en": f"Your total outstanding debt is **₹{debt:,.0f}**. Smart Savings dedicates **₹{savings_split['debt_payment']:,.0f}**/month to clear it efficiently.",
                        "ta": f"உஙகள் மொத்த கடன் **₹{debt:,.0f}**. இஸ்மார்ட் சேமிப்பு மூலம் மாதம் **₹{savings_split['debt_payment']:,.0f}** கடன் அடைக்கிறோம்.",
                        "hi": f"आपका कुल कर्ज **₹{debt:,.0f}** है। स्मार्ट बचत से हर माह **₹{savings_split['debt_payment']:,.0f}** कर्ज चुकाया जा रहा है।",
                        "te": f"మీ మొత్తం అప్పు **₹{debt:,.0f}**. స్మార్ట్ పొదుపు ద్వారా నెలకు **₹{savings_split['debt_payment']:,.0f}** చెల్లిస్తున్నాము.",
                    }.get(_ai_lang, "")

                elif any(kw in p for kw in _save_kws):
                    ans = {
                        "en": f"Your savings balance is **₹{savings_balance:,.0f}**. You generate **₹{metrics['monthly_savings']:,.0f}** fresh savings each month!",
                        "ta": f"உஙகள் சேமிப்பு நிலை **₹{savings_balance:,.0f}**. மாதம் **₹{metrics['monthly_savings']:,.0f}** புதிய சேமிப்பு கிடைக்கிறது!",
                        "hi": f"आपकी बचत **₹{savings_balance:,.0f}** है। हर माह **₹{metrics['monthly_savings']:,.0f}** नई बचत होती है!",
                        "te": f"మీ పొదుపు నిల్వ **₹{savings_balance:,.0f}**. మీరు నెలకు **₹{metrics['monthly_savings']:,.0f}** కొత్త పొదుపు సంపాదిస్తున్నారు!",
                    }.get(_ai_lang, "")

                elif any(kw in p for kw in _spend_kws):
                    ans = {
                        "en": f"Your monthly expenses total **₹{expenses:,.0f}**. Highest spend: **{_mc_name}** at ₹{spending_breakdown[_mc]:,.0f}.",
                        "ta": f"மாதச் செலவு **₹{expenses:,.0f}**. அதிக செலவு: **{_mc_name}** - ₹{spending_breakdown[_mc]:,.0f}.",
                        "hi": f"मासिक खर्च **₹{expenses:,.0f}**. सबसे अधिक खर्च: **{_mc_name}** - ₹{spending_breakdown[_mc]:,.0f}.",
                        "te": f"నెలవారీ ఖర్చు **₹{expenses:,.0f}**. అత్యధిక ఖర్చు: **{_mc_name}** - ₹{spending_breakdown[_mc]:,.0f}.",
                    }.get(_ai_lang, "")

                elif any(kw in p for kw in _risk_kws):
                    ans = {
                        "en": f"Health Score: **{metrics['financial_health_score']}/100**, Stress Score: **{metrics['financial_stress_score']}/100**. ML classifies you as **{risk_result['risk_label']}**.",
                        "ta": f"ஆரோக்கிய மதிப்பெண்: **{metrics['financial_health_score']}/100**, அழுத்த மதிப்பெண்: **{metrics['financial_stress_score']}/100**. ML மாதிரி: **{risk_result['risk_label']}**.",
                        "hi": f"स्वास्थ्य स्कोर: **{metrics['financial_health_score']}/100**, तनाव स्कोर: **{metrics['financial_stress_score']}/100**. ML श्रेणी: **{risk_result['risk_label']}**.",
                        "te": f"ఆరోగ్య స్కోరు: **{metrics['financial_health_score']}/100**, ఒత్తిడి స్కోరు: **{metrics['financial_stress_score']}/100**. ML వర్గీకరణ: **{risk_result['risk_label']}**.",
                    }.get(_ai_lang, "")

                elif any(kw in p for kw in _inc_kws):
                    ans = {
                        "en": f"You earn **₹{income:,.0f}**/month. Tip: {_tip}",
                        "ta": f"மாத வருமானம் **₹{income:,.0f}**. அறிவுரை: {_tip}",
                        "hi": f"आपकी मासिक आय **₹{income:,.0f}** है। सुझाव: {_tip}",
                        "te": f"మీ నెల ఆదాయం **₹{income:,.0f}**. సూచన: {_tip}",
                    }.get(_ai_lang, "")

                elif any(kw in p for kw in _hi_kws):
                    ans = {
                        "en": "Hi! Ask me about your debt, savings, spending, or risk score.",
                        "ta": "வணக்கம்! கடன், சேமிப்பு, செலவு அல்லது ரிஸ்க் பற்றி கேளுங்கள்!",
                        "hi": "नमस्ते! कर्ज, बचत, खर्च या जोखिम स्कोर के बारे में पूछें!",
                        "te": "నమస్కారం! అప్పు, పొదుపు, ఖర్చులు లేదా రిస్క్ గురించి అడగండి!",
                    }.get(_ai_lang, "")

                else:
                    ans = {
                        "en": f"Great question! Focus on managing your **{_mc_name}** costs. Ask me about debt, savings, spending, or risk!",
                        "ta": f"நல்ல கேள்வி! **{_mc_name}** செலவுகளை கட்டுப்படுத்துங்கள். கடன், சேமிப்பு, செலவு பற்றி கேளுங்கள்!",
                        "hi": f"अच्छा सवाल! **{_mc_name}** खर्च पर ध्यान दें. कर्ज, बचत, खर्च या जोखिम के बारे में पूछें!",
                        "te": f"మంచి ప్రశ్న! **{_mc_name}** ఖర్చులు తగ్గించండి. అప్పు, పొదుపు, ఖర్చులు గురించి అడగండి!",
                    }.get(_ai_lang, "")

                if not ans:
                    ans = f"Great question! Focus on your **{_mc_name}** costs. Ask about debt, savings, spending, or risk!" 

                st.markdown(ans)
                st.session_state.messages.append({"role": "assistant", "content": ans})

                if st.session_state.ai_voice_toggle:
                    clean_ans = ans.replace('**', '').replace('*', '').replace('₹', 'rupees ').replace("'", "\\'").replace('"', '\\"')
                    components.html(f"<script>window.parent.speakAlert('{clean_ans}');</script>", height=0, width=0)

st.divider()
st.markdown("""
<div style="text-align:center;font-size:.67rem;color:#b0bdd4;letter-spacing:.09em;padding:.6rem 0 1.4rem;">
    FDIS v3.0 &nbsp;·&nbsp; Python · Streamlit · Scikit-Learn · Plotly
    &nbsp;·&nbsp; CIP Project — SCSVMVDU Faculty of Engineering &amp; Technology
</div>""", unsafe_allow_html=True)