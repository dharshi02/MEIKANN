"""
Entity extractor for MEIKANN.
Identifies URLs, phone numbers, email addresses, and possible sender headers
from pasted messages, OCR output, or voice transcriptions.
"""

import re
from typing import Dict, List

import phonenumbers

# URL regex: matches http(s)://, www., and common bare suspicious domains
URL_FULL_RE = re.compile(
    r"(?:https?://|www\.)[^\s<>\"'\]\)]+",
    re.IGNORECASE,
)
BARE_DOMAIN_RE = re.compile(
    r"(?<![@\w/])(?:[a-z0-9](?:[a-z0-9\-]{0,61}[a-z0-9])?\.)+"
    r"(?:com|in|org|net|gov\.in|co\.in|org\.in|xyz|top|click|vip|loan|win|gq|tk|ml|cf|ga|zip|mov|buzz|monster|work|quest|cfd|sbs|icu|shop|online|site|live|club|support|info|cc|rest|bond|lat|ly|me|io)"
    r"(?:/[^\s<>\"'\]\)]*)?",
    re.IGNORECASE,
)

EMAIL_RE = re.compile(
    r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b"
)

# Matches "From: ...", "Sender: ...", etc. often present in email/SMS screenshots
SENDER_HEADER_RE = re.compile(
    r"(?:^|\n)\s*(?:from|sender|by)\s*[:\-]\s*([^\n<]{2,60})",
    re.IGNORECASE,
)

# Fallback phone pattern for short toll-free numbers or spaced numbers
PHONE_CANDIDATE_RE = re.compile(
    r"(?<!\w)(?:\+?\d[\d\s\-().]{6,16}\d)(?!\w)"
)


def _clean_url(url: str) -> str:
    return url.rstrip(".,;:!?)']\"")


def extract_urls(text: str) -> List[str]:
    if not text:
        return []
    urls: List[str] = []
    seen = set()

    # Mask emails first so domain part of an email is not misclassified as a bare URL
    email_spans = [(m.start(), m.end()) for m in EMAIL_RE.finditer(text)]

    def _in_email(pos: int) -> bool:
        return any(s <= pos < e for s, e in email_spans)

    for m in URL_FULL_RE.finditer(text):
        u = _clean_url(m.group(0))
        key = u.lower()
        if key not in seen:
            seen.add(key)
            urls.append(u)

    for m in BARE_DOMAIN_RE.finditer(text):
        if _in_email(m.start()):
            continue
        u = _clean_url(m.group(0))
        key = u.lower()
        # Avoid duplicates where bare domain is already part of a full URL
        if key in seen or any(key in existing for existing in seen):
            continue
        # Skip common abbreviation false positives
        if len(u) < 5:
            continue
        seen.add(key)
        urls.append(u)

    return urls


def extract_emails(text: str) -> List[str]:
    if not text:
        return []
    emails: List[str] = []
    seen = set()
    for m in EMAIL_RE.finditer(text):
        e = m.group(0).strip().rstrip(".,;:")
        key = e.lower()
        if key not in seen:
            seen.add(key)
            emails.append(e)
    return emails


def extract_phones(text: str, default_region: str = "IN") -> List[str]:
    if not text:
        return []
    phones: List[str] = []
    seen = set()

    # Avoid capturing substrings of URLs or order IDs like #405-1234567
    url_spans = [(m.start(), m.end()) for m in URL_FULL_RE.finditer(text)]
    order_spans = [(m.start(), m.end()) for m in re.finditer(r"(?:#|pnr\s*|order\s*#?)\s*[\d\-]+", text, re.I)]

    def _excluded(start: int, end: int) -> bool:
        return any(not (end <= s or start >= e) for s, e in url_spans + order_spans)

    # First pass: Google phonenumbers PhoneNumberMatcher
    try:
        for match in phonenumbers.PhoneNumberMatcher(text, default_region):
            if _excluded(match.start, match.end):
                continue
            raw = match.raw_string.strip()
            e164 = phonenumbers.format_number(match.number, phonenumbers.PhoneNumberFormat.E164)
            if e164 not in seen:
                seen.add(e164)
                phones.append(raw)
    except Exception:
        pass

    # Second pass: catch 10-digit Indian numbers, toll-free 1800 numbers, or short helplines written plainly
    for m in PHONE_CANDIDATE_RE.finditer(text):
        if _excluded(m.start(), m.end()):
            continue
        raw = m.group(0).strip()
        digits = re.sub(r"\D", "", raw)
        if len(digits) < 7 or len(digits) > 15:
            continue
        # Skip pure dates like 2026-12-23 or currency
        if re.match(r"^\d{4}[-/]\d{2}[-/]\d{2}$", raw):
            continue
        norm = f"+91{digits}" if len(digits) == 10 and digits[0] in "6789" else digits
        if any(norm.endswith(re.sub(r"\D", "", existing)[-10:]) for existing in phones if len(re.sub(r"\D", "", existing)) >= 10):
            continue
        if norm not in seen and raw not in phones:
            seen.add(norm)
            phones.append(raw)

    return phones


def extract_sender_names(text: str) -> List[str]:
    if not text:
        return []
    names = []
    seen = set()
    for m in SENDER_HEADER_RE.finditer(text):
        val = m.group(1).strip()
        if val and val.lower() not in seen:
            seen.add(val.lower())
            names.append(val)
    return names


def classify_input_type(text: str, urls: List[str]) -> str:
    """Determine if input is 'url_only', 'message_with_url', or 'message_only'."""
    stripped = (text or "").strip()
    if not urls:
        return "message_only"
    # If removing all URLs leaves almost no text, it's URL only
    remaining = stripped
    for u in urls:
        remaining = remaining.replace(u, "")
    remaining = re.sub(r"\s+", "", remaining)
    if len(remaining) <= 5:
        return "url_only"
    return "message_with_url"


def extract_all(text: str) -> Dict:
    urls = extract_urls(text)
    emails = extract_emails(text)
    phones = extract_phones(text)
    sender_names = extract_sender_names(text)
    input_type = classify_input_type(text, urls)
    return {
        "input_type": input_type,
        "urls": urls,
        "emails": emails,
        "phones": phones,
        "sender_names": sender_names,
    }
