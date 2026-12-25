"""
Real OCR service using Tesseract (supports English, Tamil, and Hindi).
Validates image types and sizes, applies preprocessing for better SMS/WhatsApp/email
screenshot extraction, and returns extracted text + detected sender/URL entities.
"""

import io
import os
import shutil
from typing import Dict

from PIL import Image, ImageOps, ImageFilter
import pytesseract

from services.extractor import extract_all

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"}
ALLOWED_CONTENT_TYPES = {
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/bmp",
    "image/tiff",
}
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB

LANG_MAP = {
    "en": "eng",
    "ta": "tam+eng",
    "hi": "hin+eng",
}


def is_tesseract_available() -> bool:
    return shutil.which("tesseract") is not None


def _preprocess_image(img: Image.Image) -> Image.Image:
    """Enhance screenshot readability for Tesseract OCR."""
    # Convert to RGB first if palette/RGBA
    if img.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        bg.paste(img, mask=img.split()[-1] if "A" in img.mode else None)
        img = bg
    elif img.mode != "RGB":
        img = img.convert("RGB")

    gray = ImageOps.grayscale(img)

    # Upscale small screenshots for crisper character recognition
    w, h = gray.size
    if max(w, h) < 1200:
        scale = 1.75
        gray = gray.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)

    # Mild autocontrast + sharpen
    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = gray.filter(ImageFilter.SHARPEN)
    return gray


def extract_text_from_image(image_bytes: bytes, filename: str, content_type: str, language: str = "en") -> Dict:
    """Validate and run Tesseract OCR on uploaded screenshot bytes."""
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS and content_type not in ALLOWED_CONTENT_TYPES:
        raise ValueError("Unsupported image format. Please upload a PNG, JPG, JPEG, WEBP, or BMP screenshot.")
    if len(image_bytes) == 0:
        raise ValueError("The uploaded file is empty.")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Image file exceeds the 10 MB limit.")

    if not is_tesseract_available():
        return {
            "success": False,
            "error": "Tesseract OCR engine is not installed on the server.",
            "extracted_text": "",
            "entities": extract_all(""),
        }

    try:
        with Image.open(io.BytesIO(image_bytes)) as raw_img:
            width, height = raw_img.size
            processed = _preprocess_image(raw_img)
    except Exception:
        raise ValueError("Could not read the uploaded file as a valid image.")

    tess_lang = LANG_MAP.get(language, "eng")
    # Fallback to English if requested language pack is missing
    try:
        installed = set(pytesseract.get_languages(config=""))
        parts = [p for p in tess_lang.split("+") if p in installed]
        if not parts:
            parts = ["eng"]
        tess_lang = "+".join(parts)
    except Exception:
        tess_lang = "eng"

    try:
        raw_text = pytesseract.image_to_string(processed, lang=tess_lang, config="--oem 3 --psm 6")
    except Exception as exc:
        return {
            "success": False,
            "error": f"OCR processing failed: {type(exc).__name__}",
            "extracted_text": "",
            "entities": extract_all(""),
        }

    cleaned_text = "\n".join(line.strip() for line in raw_text.splitlines() if line.strip())
    entities = extract_all(cleaned_text)

    return {
        "success": True,
        "engine": "Tesseract OCR",
        "language_used": tess_lang,
        "image_dimensions": {"width": width, "height": height},
        "extracted_text": cleaned_text,
        "entities": entities,
        "warning": (
            "OCR results may contain errors. Please review and edit the extracted text and sender details before analysis."
            if cleaned_text
            else "No readable text was detected in this image. Try a clearer screenshot or paste the text manually."
        ),
    }
