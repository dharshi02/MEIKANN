"""
Comprehensive automated tests for MEIKANN backend pipeline, ML model,
URL analysis, sender verification, OCR, multilingual output, and FastAPI endpoints.
"""

import io
import os
import sys

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app
from services.ocr_service import extract_text_from_image
from services.pipeline import run_full_analysis

client = TestClient(app)


def _make_screenshot_bytes(text_lines):
    img = Image.new("RGB", (900, 320), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    y = 30
    for line in text_lines:
        draw.text((30, y), line, fill=(10, 10, 10))
        y += 45
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health_endpoint():
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["ml_model_loaded"] is True
    assert data["tesseract_ocr_available"] is True


def test_model_info_endpoint():
    r = client.get("/api/model-info")
    assert r.status_code == 200
    data = r.json()
    assert data["model"]["loaded"] is True
    assert data["metrics"]["binary_cv_5fold"]["f1"] > 0.80


def test_otp_scam_high_risk_and_phrase_highlighting():
    text = "Congratulations! You won ₹50,000. Share your OTP immediately to claim your prize."
    res = run_full_analysis(text, language="en")
    msg = res["message_analysis"]
    assert msg["risk_level"] == "high"
    assert msg["risk_score"] >= 62
    phrases = [p["phrase"].lower() for p in msg["highlighted_phrases"]]
    assert any("otp" in p for p in phrases)
    # Verify every highlighted phrase literally exists in original text
    for p in msg["highlighted_phrases"]:
        assert text[p["start"]:p["end"]] == p["phrase"]
    assert res["helpline"]["number"] == "1930"
    assert res["helpline"]["portal_url"] == "https://cybercrime.gov.in"


def test_malicious_url_only():
    res = run_full_analysis("http://sbi-kyc-update-2026.xyz/login", language="en")
    assert res["input_type"] == "url_only"
    assert res["message_analysis"]["risk_level"] == "high"
    assert len(res["url_analysis"]) == 1
    u = res["url_analysis"][0]
    assert u["impersonated_brand"] is not None
    assert "NOT opened" in u["note"]


def test_reported_phone_verification():
    text = "Electricity board officer: Call +919876500001 immediately to prevent disconnection."
    res = run_full_analysis(text, language="en")
    phones = res["sender_verification"]["phones"]
    assert len(phones) >= 1
    assert phones[0]["status"] == "Reported"


def test_official_phone_verified_match():
    text = "For SBI banking help, call the official toll-free number 18001234."
    res = run_full_analysis(text, language="en")
    phones = res["sender_verification"]["phones"]
    assert any(p["status"] == "Verified Match" for p in phones)


def test_reported_email_and_impersonation():
    text = "HR Team: Pay Rs 1999 deposit. Contact hr.workfromhome.india@gmail-careers-pay.top"
    res = run_full_analysis(text, language="en")
    emails = res["sender_verification"]["emails"]
    assert len(emails) == 1
    assert emails[0]["status"] == "Reported"


def test_unreported_phone_is_unverified_not_safe():
    text = "Hello call me back on +919811122233 when free."
    res = run_full_analysis(text, language="en")
    phones = res["sender_verification"]["phones"]
    assert len(phones) == 1
    assert phones[0]["status"] == "Unverified"
    assert "NOT mean" in phones[0]["checks"]["reputation_check"]["detail"]


def test_genuine_message_low_risk():
    text = "Hi, are we still meeting for coffee at 5 PM today? Let me know if you want me to book a table."
    res = run_full_analysis(text, language="en")
    assert res["message_analysis"]["risk_level"] == "low"
    assert res["message_analysis"]["risk_score"] < 34


def test_uncertain_short_input():
    res = run_full_analysis("Hello", language="en")
    assert res["message_analysis"]["risk_level"] == "uncertain"


def test_multilingual_tamil_and_hindi():
    scam_ta = "உங்கள் வங்கி கணக்கு முடக்கப்படும். உடனே உங்கள் OTP எண்ணை பகிரவும்."
    res_ta = run_full_analysis(scam_ta, language="ta")
    assert res_ta["language"] == "ta"
    assert res_ta["message_analysis"]["risk_level"] in ("high", "medium")
    assert "1930" in res_ta["helpline"]["number"]

    scam_hi = "आपका बैंक खाता बंद हो जाएगा। तुरंत अपना OTP शेयर करें।"
    res_hi = run_full_analysis(scam_hi, language="hi")
    assert res_hi["language"] == "hi"
    assert res_hi["message_analysis"]["risk_level"] in ("high", "medium")
    assert "1930" in res_hi["helpline"]["number"]


def test_ocr_screenshot_endpoint():
    img_bytes = _make_screenshot_bytes([
        "From: sbi-alert@fake-verify.xyz",
        "URGENT: Share your OTP now",
        "Call +919876500001",
    ])
    resp = client.post(
        "/api/ocr",
        files={"file": ("sms.png", img_bytes, "image/png")},
        data={"language": "en"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "OTP" in data["extracted_text"].upper() or "SHARE" in data["extracted_text"].upper()
    assert data["warning"]


def test_ocr_rejects_invalid_file_type():
    resp = client.post(
        "/api/ocr",
        files={"file": ("malware.exe", b"not an image", "application/octet-stream")},
        data={"language": "en"},
    )
    assert resp.status_code == 400


def test_api_analyze_endpoint():
    resp = client.post(
        "/api/analyze",
        json={"text": "Congratulations! You won Rs 50,000. Share your OTP immediately.", "language": "en"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["message_analysis"]["risk_level"] == "high"
