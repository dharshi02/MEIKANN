"""
Unified scam detection and sender verification pipeline for MEIKANN.
All three input methods (Paste message/URL, Screenshot OCR, Voice input)
flow through `run_full_analysis()`.
"""

from typing import Dict, List, Optional

from ml.predictor import ScamPredictor
from services.extractor import extract_all
from services.sender_verifier import verify_senders
from services.translations import (
    get_category_explanation,
    get_disclaimer,
    get_helpline_info,
    get_phrase_explanation,
    get_risk_label,
    get_sender_status_label,
)
from services.url_analyzer import analyze_urls

_PREDICTOR = ScamPredictor()


def get_predictor() -> ScamPredictor:
    return _PREDICTOR


def run_full_analysis(
    text: str,
    language: str = "en",
    input_source: str = "text",
    extra_phones: Optional[List[str]] = None,
    extra_emails: Optional[List[str]] = None,
    extra_sender_names: Optional[List[str]] = None,
) -> Dict:
    lang = language if language in ("en", "ta", "hi") else "en"
    raw_text = (text or "").strip()

    # 1. Extract entities from message text (+ merge any user-confirmed OCR/manual sender fields)
    entities = extract_all(raw_text)
    if extra_phones:
        for p in extra_phones:
            p_clean = p.strip()
            if p_clean and p_clean not in entities["phones"]:
                entities["phones"].append(p_clean)
    if extra_emails:
        for e in extra_emails:
            e_clean = e.strip()
            if e_clean and e_clean not in entities["emails"]:
                entities["emails"].append(e_clean)
    if extra_sender_names:
        for s in extra_sender_names:
            s_clean = s.strip()
            if s_clean and s_clean not in entities["sender_names"]:
                entities["sender_names"].append(s_clean)

    # 2. ML Scam Classification & exact-substring phrase extraction
    ml_result = _PREDICTOR.predict(raw_text)

    # Enrich suspicious phrases with translated explanations
    highlighted_phrases = []
    for item in ml_result.get("suspicious_phrases", []):
        highlighted_phrases.append({
            **item,
            "explanation": get_phrase_explanation(item["reason_key"], lang),
        })

    # 3. Safe URL analysis (never opens URLs)
    url_results = analyze_urls(entities["urls"])
    max_url_score = max((u["risk_score"] for u in url_results), default=0)
    any_official_url = any(u.get("is_official") for u in url_results)
    any_impersonated_url = any(u.get("impersonated_brand") for u in url_results)

    # 4. Separate Sender Verification (phone & email)
    sender_verification = verify_senders(
        phones=entities["phones"],
        emails=entities["emails"],
        message_text=raw_text,
    )
    for ph in sender_verification["phones"]:
        ph["status_label"] = get_sender_status_label(ph["status"], lang)
    for em in sender_verification["emails"]:
        em["status_label"] = get_sender_status_label(em["status"], lang)

    reported_senders = (
        sum(1 for p in sender_verification["phones"] if p["status"] == "Reported")
        + sum(1 for e in sender_verification["emails"] if e["status"] == "Reported")
    )
    impersonation_warnings = (
        sum(1 for p in sender_verification["phones"] if p.get("impersonation_warning"))
        + sum(1 for e in sender_verification["emails"] if e.get("impersonation_warning"))
    )

    # 5. Transparent, evidence-based Risk Score (0–100)
    reasons: List[str] = []
    ml_prob = ml_result.get("scam_probability")
    has_safety_disclaimer = ml_result.get("has_safety_disclaimer", False)

    if entities["input_type"] == "url_only" and url_results:
        # When user pastes only a URL, weight static URL analysis heavily
        base_ml = (ml_prob * 100.0) if ml_prob is not None else 40.0
        if any_official_url and max_url_score < 20:
            risk_score = min(15, max_url_score)
            reasons.append("The URL matches a publicly known official domain with no suspicious structural indicators.")
        else:
            risk_score = int(round(0.35 * base_ml + 0.65 * max_url_score))
            if max_url_score >= 40:
                reasons.append(f"URL structure analysis flagged elevated risk indicators ({max_url_score}/100).")
    else:
        if ml_prob is not None:
            risk_score = ml_prob * 62.0
            reasons.append(f"ML text classifier estimated {int(round(ml_prob * 100))}% similarity to known scam language patterns.")
        else:
            risk_score = 0.0
            reasons.append("ML model unavailable; score relies solely on heuristic checks.")

        # Phrase contribution (capped at +30)
        if highlighted_phrases:
            phrase_boost = min(30.0, sum(p["weight"] for p in highlighted_phrases) * 0.55)
            risk_score += phrase_boost
            reasons.append(f"Identified {len(highlighted_phrases)} suspicious phrase(s) directly inside the message.")

        # URL contribution
        if max_url_score > 0:
            url_boost = max_url_score * 0.30
            risk_score += url_boost
            reasons.append(f"Embedded URL analysis added risk signals (highest URL score: {max_url_score}/100).")
        elif any_official_url and not highlighted_phrases:
            risk_score -= 10.0
            reasons.append("Referenced URL matches a publicly known official domain.")

        # Genuine safety disclaimer (e.g., "Never share your OTP with anyone")
        if has_safety_disclaimer and not highlighted_phrases and max_url_score < 30:
            risk_score -= 18.0
            reasons.append("Message includes a standard security reminder warning users NOT to share sensitive codes.")

    # Sender reputation / impersonation contribution to overall context note
    if reported_senders > 0:
        risk_score += 22.0
        reasons.append(f"{reported_senders} extracted sender contact(s) matched local reported-scam records.")
    if impersonation_warnings > 0:
        risk_score += 12.0
        reasons.append(f"{impersonation_warnings} sender contact(s) did not match the official domain/number of the organization mentioned.")

    risk_score = int(round(max(0, min(100, risk_score))))

    # 6. Determine risk category (strictly respects uncertain state)
    uncertain = ml_result.get("uncertain", False) and not highlighted_phrases and max_url_score < 35 and reported_senders == 0
    if uncertain and entities["input_type"] != "url_only":
        risk_level = "uncertain"
        predicted_category = "uncertain"
    elif risk_score >= 62 or (reported_senders > 0 and risk_score >= 45) or any_impersonated_url:
        risk_level = "high"
        predicted_category = ml_result["predicted_category"]
        if predicted_category in ("genuine", "uncertain"):
            predicted_category = "malicious_url" if (max_url_score >= 40 or any_impersonated_url) else (
                highlighted_phrases[0]["category_hint"] if highlighted_phrases else "phishing"
            )
    elif risk_score >= 34 or (max_url_score >= 30 and not any_official_url):
        risk_level = "medium"
        predicted_category = ml_result["predicted_category"]
        if predicted_category in ("genuine", "uncertain"):
            predicted_category = "malicious_url" if max_url_score >= 30 else (
                highlighted_phrases[0]["category_hint"] if highlighted_phrases else "phishing"
            )
    else:
        risk_level = "low"
        predicted_category = "genuine"

    category_explanation = get_category_explanation(predicted_category, lang)

    # 7. Build summary explanation in selected language
    risk_label = get_risk_label(risk_level, lang)
    if lang == "ta":
        summary_text = (
            f"மதிப்பீட்டு முடிவு: {risk_label} (ஆபத்து மதிப்பெண்: {risk_score}/100). "
            f"{category_explanation['scenario']}"
        )
        tts_text = (
            f"{risk_label}. ஆபத்து மதிப்பெண் நூற்றுக்கு {risk_score}. "
            f"{category_explanation['title']}. "
            f"{category_explanation['scenario']} "
            f"பரிந்துரை: {category_explanation['actions'][0]}"
        )
    elif lang == "hi":
        summary_text = (
            f"मूल्यांकन परिणाम: {risk_label} (जोखिम स्कोर: {risk_score}/100)। "
            f"{category_explanation['scenario']}"
        )
        tts_text = (
            f"{risk_label}। जोखिम स्कोर सौ में से {risk_score}। "
            f"{category_explanation['title']}। "
            f"{category_explanation['scenario']} "
            f"सुझाव: {category_explanation['actions'][0]}"
        )
    else:
        summary_text = (
            f"Assessment result: {risk_label} (Risk Score: {risk_score}/100). "
            f"{category_explanation['scenario']}"
        )
        tts_text = (
            f"{risk_label}. Risk score {risk_score} out of 100. "
            f"{category_explanation['title']}. "
            f"{category_explanation['scenario']} "
            f"Recommended action: {category_explanation['actions'][0]}"
        )

    return {
        "language": lang,
        "input_source": input_source,
        "input_type": entities["input_type"],
        "original_text": raw_text,
        "message_analysis": {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "risk_label": risk_label,
            "experimental_label": get_disclaimer(lang),
            "predicted_category": predicted_category,
            "category_title": category_explanation["title"],
            "possible_scenario": category_explanation["scenario"],
            "potential_consequences": category_explanation["consequence"],
            "recommended_actions": category_explanation["actions"],
            "summary_explanation": summary_text,
            "tts_text": tts_text,
            "reasons": reasons,
            "highlighted_phrases": highlighted_phrases,
            "ml_details": {
                "model_available": ml_result.get("available", False),
                "scam_probability": ml_result.get("scam_probability"),
                "confidence": ml_result.get("confidence"),
                "uncertain": uncertain,
                "uncertainty_reason": ml_result.get("uncertainty_reason"),
                "top_categories": ml_result.get("top_categories", []),
            },
        },
        "entities_extracted": entities,
        "url_analysis": url_results,
        "sender_verification": sender_verification,
        "helpline": get_helpline_info(lang),
    }
