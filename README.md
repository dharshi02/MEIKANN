# MEIKANN — Understand Before You Trust

**MEIKANN** is an AI-powered multilingual scam detection and sender verification web application supporting **English**, **Tamil (தமிழ்)**, and **Hindi (हिन्दी)**.

It combines a trained machine learning classifier, explainable suspicious-phrase highlighting, safe URL inspection, Tesseract OCR for screenshots, speech-to-text voice input, separate phone/email sender verification, and India's official Cybercrime Helpline (**1930** / https://cybercrime.gov.in).

---

## Key Features

- **Introductory Session Pop-up**: Explains *Check a Message*, *Upload a Screenshot*, and *Check a Sender* before displaying the dashboard on a new session.
- **Multilingual End-to-End Flow**: Consistent English, Tamil, and Hindi translations across UI, explanations, scam scenarios, safety recommendations, text-to-speech (Read Aloud), and helpline details.
- **Unified Input Hub**:
  - **Paste Message or URL**: Single input area that automatically detects message-only, URL-only, or combined message + URL content.
  - **Screenshot OCR**: Upload SMS, WhatsApp, or email screenshots; extracts text, URLs, phone numbers, email addresses, and sender names using **Tesseract OCR** (`eng`, `tam`, `hin`) with an editable confirmation screen and preserved image reference.
  - **Voice Input**: Live browser Web Speech API microphone input plus server-side audio upload transcription (`/api/transcribe`) with editable text before analysis.
- **Real ML Scam Detection Engine**: Trained `scikit-learn` TF-IDF (word + character n-grams) + Logistic Regression binary & multi-class classifiers covering 10 scam categories plus genuine messages (`model.joblib`). Returns `Uncertain` when input is too short or borderline.
- **Safe URL Analysis**: Static parsing checking IP-address URLs, brand impersonation/typosquatting, suspicious TLDs, URL shorteners, excessive subdomains, APK/executable downloads, and optional **Google Safe Browsing API v4** checks. **Never automatically opens submitted URLs.**
- **Separate Sender Verification**:
  - **Phone numbers**: Format validation (`phonenumbers`), country code/region, published official contact reference matching, local reported-number check, and brand impersonation warnings.
  - **Email addresses**: Syntax check, domain extraction, real DNS lookups for **MX**, **SPF**, **DMARC**, and common **DKIM** selectors (`dnspython`), free-provider warnings, and brand impersonation detection.
  - Returns one of: `Verified Match`, `Reported`, `Unverified`, or `Unable to Check`.
- **Explainable Risk Score (0–100)**: Derived from ML probability, exact-substring phrase weights, URL score, and sender checks. Clearly labeled as an experimental model-based assessment.
- **Cybercrime Helpline (India)**: Prominent **1930** (`tel:1930`) Call Now button and **https://cybercrime.gov.in** reporting link.

---

## Project Structure

```
meikann/
├── backend/
│   ├── app.py                  # FastAPI server (API + built frontend serving)
│   ├── requirements.txt        # Python dependencies
│   ├── .env.example            # Optional API key config template
│   ├── data/
│   │   ├── training_data.py    # Curated EN / TA / HI scam & genuine dataset
│   │   └── reference_db.json   # Official public contacts & local test records
│   ├── ml/
│   │   ├── train_model.py      # Trains & evaluates models (5-fold CV)
│   │   ├── model.joblib        # Saved trained artifact
│   │   ├── metrics.json        # Saved CV metrics
│   │   └── predictor.py        # Inference + exact-substring phrase extractor
│   ├── services/
│   │   ├── extractor.py        # URL / phone / email / sender extraction
│   │   ├── url_analyzer.py     # Safe static URL + optional Safe Browsing check
│   │   ├── sender_verifier.py  # Phone & email DNS/reference verification
│   │   ├── ocr_service.py      # Tesseract OCR + Pillow preprocessing
│   │   ├── voice_service.py    # Audio conversion (ffmpeg) + SpeechRecognition
│   │   ├── translations.py     # EN / TA / HI explanations & helpline text
│   │   └── pipeline.py         # Common unified analysis pipeline
│   └── tests/
│       └── test_pipeline.py    # 14 automated pytest checks
└── frontend/
    ├── index.html
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── index.css
        ├── i18n/uiText.js
        ├── services/api.js
        └── components/
            ├── IntroModal.jsx
            ├── Navbar.jsx
            ├── Dashboard.jsx
            ├── LanguageSelector.jsx
            ├── InputHub.jsx
            ├── ResultsView.jsx
            ├── RiskGauge.jsx
            ├── HighlightedMessage.jsx
            └── HelplineCard.jsx
```

---

## Setup & Execution

### 1. System Dependencies (for OCR & Audio Conversion)

```bash
sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-tam tesseract-ocr-hin ffmpeg
```

### 2. Backend Setup

```bash
cd meikann/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Optional: configure Google Safe Browsing API v4 for live URL reputation checks
cp .env.example .env

# Train / retrain the ML model (outputs ml/model.joblib and ml/metrics.json)
python3 ml/train_model.py

# Run automated tests
pytest -v tests/test_pipeline.py

# Start FastAPI server (serves API on /api/* and built frontend if frontend/dist exists)
uvicorn app:app --host 0.0.0.0 --port 8000
```

### 3. Frontend Setup

```bash
cd meikann/frontend
npm install

# Development server (proxies /api -> http://127.0.0.1:8000)
npm run dev

# Production build (served directly by FastAPI on port 8000)
npm run build
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Service status, ML model loaded, Tesseract availability, Safe Browsing key status |
| `GET` | `/api/model-info` | Trained model metadata and 5-fold cross-validation metrics |
| `POST` | `/api/analyze` | Unified analysis pipeline (text, URL, OCR-confirmed text, voice transcription) |
| `POST` | `/api/analyze-url` | Standalone safe URL analysis |
| `POST` | `/api/ocr` | Multipart screenshot upload → Tesseract OCR → editable text + entities |
| `POST` | `/api/transcribe` | Multipart audio upload → speech-to-text transcription |
| `POST` | `/api/verify-sender` | Standalone phone & email verification |

---

## Current Model Evaluation (5-Fold Stratified CV)

Trained on 200 curated English, Tamil, and Hindi samples across 11 classes (10 scam categories + genuine):
- **Binary Scam Detector**: Accuracy `88.5%`, Precision `88.1%`, Recall `99.4%`, F1 `93.4%`
- **Multi-class Category Classifier**: Accuracy `67.0%`, Macro F1 `64.1%`, Weighted F1 `66.3%`

> **Note:** Risk scores and predictions are experimental model-based assessments, not guaranteed probabilities of fraud. Local reference database entries do not represent an exhaustive national telecom/email registry, and unreported senders are never assumed safe.

---

## Security & Privacy Notes

- API keys are loaded from environment variables (`.env`) and never exposed to the frontend.
- Submitted URLs are never opened, fetched, or executed automatically.
- Uploaded screenshots and audio files are processed transiently and not stored permanently on disk.
"# MEIKANN" 
"# MEIKANN" 
