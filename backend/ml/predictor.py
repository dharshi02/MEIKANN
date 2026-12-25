"""
Inference engine and explainable suspicious-phrase extractor for MEIKANN.
Only highlights phrases that ACTUALLY exist in the submitted text.
"""

import os
import re
from typing import Dict, List, Tuple

import joblib
import numpy as np

from ml.train_model import MODEL_PATH, preprocess_text

# Regex-based explainable phrase detectors (exact substring matching only).
# Each entry: (pattern, reason_key, weight, category_hint)
SUSPICIOUS_PATTERNS: List[Tuple[str, str, int, str]] = [
    # OTP / sensitive codes
    (r"(?:share|send|forward|tell|provide|give|read(?:\s+out|\s+back)?)\s+(?:us\s+|me\s+)?(?:your\s+|the\s+)?(?:\d[\s\-]?digit\s+)?(?:otp|one\s+time\s+password|verification\s+code|security\s+code)", "otp_request", 28, "otp_scam"),
    (r"otp\s*(?:எண்ணை|ஐ)?\s*(?:பகிரவும்|சொல்லவும்|அனுப்பவும்)", "otp_request", 28, "otp_scam"),
    (r"otp\s*(?:शेयर|बताएं|भेजें|दें)", "otp_request", 28, "otp_scam"),
    (r"(?:enter|share|tell|provide)\s+(?:your\s+)?(?:upi\s+pin|mpin|atm\s+pin|cvv|card\s+number|netbanking\s+password|password)", "credential_request", 30, "phishing"),
    (r"upi\s*pin\s*(?:ஐ)?\s*(?:உள்ளிட|உள்ளிட்டு|பகிர)", "credential_request", 30, "payment_fraud"),
    (r"upi\s*पिन\s*(?:दर्ज|डालें|बताएं)", "credential_request", 30, "payment_fraud"),

    # Prize / lottery claims
    (r"\b(?:won|win)\s+(?:rs\.?|inr|₹|\$)?\s*[\d,]+(?:\s*(?:lakhs?|crores?|k|thousand))?", "prize_claim", 20, "lottery_prize"),
    (r"\bclaim\s+(?:your\s+)?(?:prize|reward|jackpot|gift\s+voucher|lottery|cashback|free\s+\w+)", "prize_claim", 20, "lottery_prize"),
    (r"\blucky\s+(?:winner|draw|customer)\b", "prize_claim", 16, "lottery_prize"),
    (r"\b(?:lottery|jackpot|kbc\s+lucky\s+draw|bumper\s+prize)\b", "prize_claim", 20, "lottery_prize"),
    (r"பரிசு\s*(?:வென்றுள்ளீர்கள்|தொகை|பெற)", "prize_claim", 20, "lottery_prize"),
    (r"(?:लॉटरी|इनाम|लाख\s*रुपये\s*जीते)", "prize_claim", 20, "lottery_prize"),

    # Urgency & threats
    (r"\b(?:account|sim|card|upi|wallet|netbanking|electricity|power|gas|number)\s+(?:will\s+be|has\s+been|is)\s+(?:blocked|suspended|deactivated|frozen|disconnected|restricted|disabled|blacklisted)\b", "account_threat", 22, "fake_bank"),
    (r"\b(?:immediately|urgently|urgent|right\s+now|within\s+\d+\s*(?:hours?|hrs?|minutes?|mins?)|before\s+midnight|tonight|final\s+warning|action\s+required)\b", "urgency_pressure", 12, "phishing"),
    (r"(?:முடக்கப்படும்|முடக்கப்பட்டது|உடனே)", "urgency_pressure", 14, "fake_bank"),
    (r"(?:ब्लॉक\s*हो\s*जाएगा|बंद\s*हो\s*जाएगा|निलंबित|तुरंत|अभी)", "urgency_pressure", 14, "fake_bank"),

    # KYC / PAN / Aadhaar pressure
    (r"\b(?:kyc\s+(?:update|expired|pending|verification|re-verification)|update\s+(?:your\s+)?(?:pan|aadhaar|aadhar|kyc)|pan[\s\-]+(?:aadhaar|aadhar)\s+link)\b", "kyc_lure", 20, "fake_bank"),

    # Payment / upfront fee / QR trap
    (r"\b(?:pay|send|transfer|deposit)\s+(?:a\s+)?(?:refundable\s+)?(?:rs\.?|inr|₹|\$)?\s*[\d,]+\s*(?:registration|processing|security|tax|gst|clearance|delivery|courier|booking|stamp|handling|verification)?\s*(?:fee|charge|deposit|amount)?\b", "upfront_fee", 18, "money_transfer"),
    (r"\bscan\s+(?:this\s+)?qr\s+code\b", "qr_trap", 24, "payment_fraud"),
    (r"\b(?:collect\s+request|receive\s+(?:money|payment|refund)\s+.*pin)\b", "qr_trap", 22, "payment_fraud"),
    (r"qr\s*குறியீட்டை\s*ஸ்கேன்", "qr_trap", 24, "payment_fraud"),
    (r"qr\s*कोड\s*को\s*स्कैन", "qr_trap", 24, "payment_fraud"),
    (r"\b(?:double\s+your\s+money|guaranteed\s+(?:return|profit|10x)|vip\s+(?:signal|channel))\b", "investment_lure", 22, "payment_fraud"),

    # Fake jobs
    (r"\b(?:work\s+from\s+home|part[\s\-]?time\s+job|earn\s+(?:rs\.?|inr|₹)?\s*[\d,]+\s*(?:daily|per\s+day|weekly)|liking\s+(?:youtube|instagram)\s+videos|rating\s+hotels|prepaid\s+task|telegram\s+task|no\s+interview\s+required)\b", "fake_job_lure", 20, "fake_job"),
    (r"வீட்டில்\s*இருந்தே\s*வேலை|தினமும்\s*ரூ\.?\s*\d+", "fake_job_lure", 20, "fake_job"),
    (r"घर\s*बैठे\s*पार्ट\s*टाइम\s*जॉब|रोज़ाना\s*\d+", "fake_job_lure", 20, "fake_job"),

    # Remote access apps & APK lures
    (r"\b(?:anydesk|teamviewer|quicksupport|rustdesk|screen\s+sharing\s+code|share\s+your\s+screen)\b", "remote_access_app", 28, "fake_customer_care"),
    (r"\b\w*\.apk\b|download\s+(?:this\s+)?apk", "apk_lure", 26, "fake_customer_care"),

    # Impersonation / digital arrest
    (r"\b(?:digital\s+arrest|cyber\s*(?:crime|cell)\s+police|cbi\s+officer|customs\s+officer|arrest\s+warrant|illegal\s+(?:drugs|parcel|passports)|money\s+laundering|trai\s*:)\b", "authority_impersonation", 26, "impersonation"),
    (r"சைபர்\s*கிரைம்\s*போலீஸ்|போதைப்பொருள்\s*பார்சல்", "authority_impersonation", 26, "impersonation"),
    (r"डिजिटल\s*अरेस्ट|मुंबई\s*पुलिस", "authority_impersonation", 26, "impersonation"),
    (r"\b(?:gift\s+cards?|buy\s+\d+\s+amazon\s+gift)\b", "gift_card_lure", 24, "impersonation"),

    # Phishing click lure
    (r"\b(?:click\s+(?:here|this\s+link|the\s+link\s+below)|verify\s+(?:now|here|your\s+identity|your\s+account)|login\s+(?:here|immediately)\s+to\s+(?:restore|verify|unlock))\b", "click_lure", 16, "phishing"),
]

# Safety disclaimer detection (e.g., genuine bank OTP SMS warning NOT to share OTP)
SAFETY_DISCLAIMER_RE = re.compile(
    r"\b(?:never\s+share|do\s+not\s+share|don't\s+share|employees?\s+never\s+ask|bank\s+never\s+asks)\b",
    re.IGNORECASE,
)


class ScamPredictor:
    def __init__(self, model_path: str = MODEL_PATH):
        self.model_path = model_path
        self.artifact = None
        self.load()

    def load(self):
        if os.path.exists(self.model_path):
            self.artifact = joblib.load(self.model_path)
        else:
            self.artifact = None

    @property
    def is_loaded(self) -> bool:
        return self.artifact is not None

    def get_model_info(self) -> Dict:
        if not self.artifact:
            return {"loaded": False}
        return {
            "loaded": True,
            "version": self.artifact.get("version"),
            "trained_at": self.artifact.get("trained_at"),
            "sample_count": self.artifact.get("sample_count"),
            "classes": self.artifact.get("classes"),
            "note": self.artifact.get("note"),
        }

    def extract_suspicious_phrases(self, text: str) -> List[Dict]:
        """Return deduplicated list of suspicious phrases that literally appear in `text`."""
        if not text:
            return []
        found = []
        seen_spans = []
        has_safety_disclaimer = bool(SAFETY_DISCLAIMER_RE.search(text))

        for pattern, reason_key, weight, category_hint in SUSPICIOUS_PATTERNS:
            for m in re.finditer(pattern, text, flags=re.IGNORECASE):
                start, end = m.start(), m.end()
                phrase = text[start:end].strip()
                if not phrase:
                    continue
                # Skip if overlapping with an already captured higher-priority span
                if any(not (end <= s or start >= e) for s, e in seen_spans):
                    continue
                # Don't flag "share your OTP" when part of a genuine "never share your OTP" warning
                if reason_key in ("otp_request", "credential_request") and has_safety_disclaimer:
                    context_before = text[max(0, start - 20):start].lower()
                    if any(neg in context_before for neg in ("never", "do not", "don't", "not ")):
                        continue
                seen_spans.append((start, end))
                found.append({
                    "phrase": phrase,
                    "start": start,
                    "end": end,
                    "reason_key": reason_key,
                    "weight": weight,
                    "category_hint": category_hint,
                })
        found.sort(key=lambda item: item["start"])
        return found

    def predict(self, raw_text: str) -> Dict:
        if not self.is_loaded:
            return {
                "available": False,
                "scam_probability": None,
                "predicted_category": "uncertain",
                "confidence": 0.0,
                "uncertain": True,
                "top_categories": [],
                "suspicious_phrases": self.extract_suspicious_phrases(raw_text),
            }

        cleaned = preprocess_text(raw_text)
        word_count = len(raw_text.strip().split())
        char_count = len(raw_text.strip())

        suspicious_phrases = self.extract_suspicious_phrases(raw_text)
        has_safety_disclaimer = bool(SAFETY_DISCLAIMER_RE.search(raw_text))

        binary_model = self.artifact["binary_model"]
        multiclass_model = self.artifact["multiclass_model"]

        bin_proba = binary_model.predict_proba([cleaned])[0]
        scam_prob = float(bin_proba[1])  # P(scam)

        multi_proba = multiclass_model.predict_proba([cleaned])[0]
        classes = list(multiclass_model.classes_)
        ranked_idx = np.argsort(multi_proba)[::-1]

        top_categories = [
            {
                "category": str(classes[i]),
                "probability": round(float(multi_proba[i]), 4),
            }
            for i in ranked_idx[:3]
        ]

        predicted_cat = top_categories[0]["category"]
        top_cat_prob = top_categories[0]["probability"]

        # If content is extremely short (and not a URL or strong phrase), mark uncertain
        is_too_short = char_count < 12 and word_count <= 2 and not suspicious_phrases and not re.search(r"https?://|www\.", raw_text, re.I)
        # If model probability is near the decision boundary with no clear phrases, mark uncertain
        is_ambiguous = (0.38 <= scam_prob <= 0.60) and len(suspicious_phrases) == 0

        uncertain = bool(is_too_short or is_ambiguous)

        # If predicted genuine but has safety disclaimer and no suspicious phrases, trust genuine strongly
        if has_safety_disclaimer and not suspicious_phrases and scam_prob < 0.65:
            predicted_cat = "genuine"

        # If clearly scam by binary model or strong phrases, choose best non-genuine category
        if (scam_prob >= 0.55 or len(suspicious_phrases) >= 2) and predicted_cat == "genuine":
            non_genuine = [c for c in top_categories if c["category"] != "genuine"]
            if non_genuine:
                predicted_cat = non_genuine[0]["category"]
            elif suspicious_phrases:
                predicted_cat = suspicious_phrases[0]["category_hint"]

        if uncertain and not suspicious_phrases:
            predicted_cat = "uncertain"

        return {
            "available": True,
            "scam_probability": round(scam_prob, 4),
            "predicted_category": predicted_cat,
            "confidence": round(max(scam_prob, 1.0 - scam_prob), 4),
            "category_confidence": round(top_cat_prob, 4),
            "uncertain": uncertain,
            "uncertainty_reason": (
                "Input is too short or incomplete for reliable classification."
                if is_too_short
                else ("Model confidence is borderline; review manually." if is_ambiguous else None)
            ),
            "has_safety_disclaimer": has_safety_disclaimer,
            "top_categories": top_categories,
            "suspicious_phrases": suspicious_phrases,
        }
