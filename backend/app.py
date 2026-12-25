"""
MEIKANN FastAPI Backend Server
Provides separate endpoints for:
  - /api/health
  - /api/model-info
  - /api/analyze (unified text/URL/OCR/voice pipeline)
  - /api/analyze-url
  - /api/ocr
  - /api/transcribe
  - /api/verify-sender
"""

import json
import os
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv()

from services.ocr_service import extract_text_from_image, is_tesseract_available
from services.pipeline import get_predictor, run_full_analysis
from services.sender_verifier import verify_senders
from services.url_analyzer import analyze_url
from services.voice_service import transcribe_audio

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
METRICS_PATH = os.path.join(BASE_DIR, "ml", "metrics.json")
FRONTEND_DIST = os.path.join(os.path.dirname(BASE_DIR), "frontend", "dist")

app = FastAPI(
    title="MEIKANN API",
    description="AI-Powered Multilingual Scam Detection and Sender Verification System",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000)
    language: str = Field(default="en")
    input_source: str = Field(default="text")
    extra_phones: Optional[List[str]] = None
    extra_emails: Optional[List[str]] = None
    extra_sender_names: Optional[List[str]] = None


class UrlAnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=3, max_length=2000)


class SenderVerifyRequest(BaseModel):
    phones: List[str] = Field(default_factory=list)
    emails: List[str] = Field(default_factory=list)
    message_text: str = Field(default="")


@app.get("/api/health")
def health_check():
    predictor = get_predictor()
    return {
        "status": "ok",
        "service": "MEIKANN Backend",
        "ml_model_loaded": predictor.is_loaded,
        "tesseract_ocr_available": is_tesseract_available(),
        "safe_browsing_configured": bool(os.getenv("GOOGLE_SAFE_BROWSING_API_KEY", "").strip()),
    }


@app.get("/api/model-info")
def model_info():
    predictor = get_predictor()
    info = predictor.get_model_info()
    metrics = None
    if os.path.exists(METRICS_PATH):
        with open(METRICS_PATH, "r", encoding="utf-8") as f:
            metrics = json.load(f)
    return {
        "model": info,
        "metrics": metrics,
    }


@app.post("/api/analyze")
def api_analyze(payload: AnalyzeRequest):
    cleaned = payload.text.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Please enter a message, URL, or extracted text to analyze.")
    try:
        return run_full_analysis(
            text=cleaned,
            language=payload.language,
            input_source=payload.input_source,
            extra_phones=payload.extra_phones,
            extra_emails=payload.extra_emails,
            extra_sender_names=payload.extra_sender_names,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed safely ({type(exc).__name__}).")


@app.post("/api/analyze-url")
def api_analyze_url(payload: UrlAnalyzeRequest):
    cleaned = payload.url.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Please provide a URL to analyze.")
    return analyze_url(cleaned)


@app.post("/api/verify-sender")
def api_verify_sender(payload: SenderVerifyRequest):
    if not payload.phones and not payload.emails:
        raise HTTPException(status_code=400, detail="Provide at least one phone number or email address to verify.")
    return verify_senders(
        phones=payload.phones,
        emails=payload.emails,
        message_text=payload.message_text,
    )


@app.post("/api/ocr")
async def api_ocr(
    file: UploadFile = File(...),
    language: str = Form("en"),
):
    try:
        image_bytes = await file.read()
        result = extract_text_from_image(
            image_bytes=image_bytes,
            filename=file.filename or "upload.png",
            content_type=file.content_type or "image/png",
            language=language,
        )
        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"OCR processing error ({type(exc).__name__}).")


@app.post("/api/transcribe")
async def api_transcribe(
    file: UploadFile = File(...),
    language: str = Form("en"),
):
    try:
        audio_bytes = await file.read()
        result = transcribe_audio(
            audio_bytes=audio_bytes,
            filename=file.filename or "recording.webm",
            language=language,
        )
        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice transcription error ({type(exc).__name__}).")


# Serve production React frontend if built
if os.path.isdir(FRONTEND_DIST):
    assets_dir = os.path.join(FRONTEND_DIST, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = os.path.join(FRONTEND_DIST, full_path)
        if full_path and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
