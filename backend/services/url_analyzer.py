"""
Safe URL analysis engine for MEIKANN.
IMPORTANT: Never visits, fetches, or automatically opens submitted URLs!
Uses safe static parsing + optional third-party reputation APIs when env keys are configured.
"""

import ipaddress
import json
import os
import re
from typing import Dict, List
from urllib.parse import urlparse

import httpx

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_DB_PATH = os.path.join(BASE_DIR, "data", "reference_db.json")

with open(REF_DB_PATH, "r", encoding="utf-8") as f:
    REF_DB = json.load(f)

SUSPICIOUS_TLDS = set(REF_DB.get("suspicious_tlds", []))
URL_SHORTENERS = set(REF_DB.get("url_shorteners", []))
OFFICIAL_BRANDS = REF_DB.get("official_brands", [])

SUSPICIOUS_URL_KEYWORDS = [
    "login", "signin", "verify", "secure", "update", "kyc", "pan",
    "aadhaar", "aadhar", "refund", "claim", "prize", "win", "cashback",
    "reward", "bonus", "gift", "free", "suspend", "blocked", "alert",
    "billing", "wallet", "upi", "pin", "otp", "auth", "account", "apk",
    "giveaway", "lucky", "lottery", "bank", "netbanking", "reset",
]


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if len(a) < len(b):
        return _levenshtein(b, a)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            ins = prev[j + 1] + 1
            dele = curr[j] + 1
            sub = prev[j] + (ca != cb)
            curr.append(min(ins, dele, sub))
        prev = curr
    return prev[-1]


def _is_ip_host(host: str) -> bool:
    if not host:
        return False
    h = host.strip("[]")
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return False


def _normalize_homoglyphs(domain: str) -> str:
    """Replace common digit/letter lookalikes (e.g., 0->o, 1->l, 3->e, 5->s)."""
    table = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "@": "a"})
    return domain.translate(table)


def _check_brand_impersonation(hostname: str) -> Dict:
    """Check if hostname is an official domain or possibly impersonating a known brand."""
    host = hostname.lower().lstrip("www.")
    # Exact official match (or genuine subdomain of official domain)
    for brand in OFFICIAL_BRANDS:
        for od in brand["official_domains"]:
            od_l = od.lower()
            if host == od_l or host.endswith("." + od_l):
                return {"is_official": True, "brand": brand["name"], "impersonated_brand": None, "official_domain": od_l}

    # Check if host contains brand keyword or homoglyph match on a non-official domain
    host_norm = _normalize_homoglyphs(host)
    parts = host_norm.split(".")
    sld = parts[-2] if len(parts) >= 2 else host_norm

    for brand in OFFICIAL_BRANDS:
        for od in brand["official_domains"]:
            od_l = od.lower()
            od_label = od_l.split(".")[0]
            if len(od_label) < 3:
                continue
            # Subdomain / compound keyword abuse (e.g., sbi-kyc-update.xyz, secure.hdfcbank.alert.xyz)
            if od_label in host_norm and not (host == od_l or host.endswith("." + od_l)):
                return {
                    "is_official": False,
                    "brand": None,
                    "impersonated_brand": brand["name"],
                    "official_domain": od_l,
                    "reason": f"Contains '{od_label}' outside official domain '{od_l}'",
                }
            # Typosquatting distance (e.g., amaz0n -> amazon, g00gle -> google)
            if abs(len(sld) - len(od_label)) <= 2 and len(od_label) >= 4:
                dist = _levenshtein(sld, od_label)
                if 1 <= dist <= 2:
                    return {
                        "is_official": False,
                        "brand": None,
                        "impersonated_brand": brand["name"],
                        "official_domain": od_l,
                        "reason": f"Domain '{sld}' closely resembles '{od_label}' (possible typosquatting)",
                    }
    return {"is_official": False, "brand": None, "impersonated_brand": None, "official_domain": None}


def _check_safe_browsing(url: str) -> Dict:
    """Optional Google Safe Browsing v4 check if GOOGLE_SAFE_BROWSING_API_KEY is set."""
    api_key = os.getenv("GOOGLE_SAFE_BROWSING_API_KEY", "").strip()
    if not api_key:
        return {
            "checked": False,
            "service": "Google Safe Browsing",
            "status": "unavailable",
            "detail": "Live URL reputation check unavailable (GOOGLE_SAFE_BROWSING_API_KEY not configured).",
        }
    try:
        endpoint = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={api_key}"
        payload = {
            "client": {"clientId": "meikann", "clientVersion": "1.0.0"},
            "threatInfo": {
                "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"],
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [{"url": url}],
            },
        }
        with httpx.Client(timeout=6.0) as client:
            resp = client.post(endpoint, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                matches = data.get("matches", [])
                if matches:
                    threat_types = list({m.get("threatType", "THREAT") for m in matches})
                    return {
                        "checked": True,
                        "service": "Google Safe Browsing",
                        "status": "malicious",
                        "detail": f"Flagged by Google Safe Browsing: {', '.join(threat_types)}.",
                    }
                return {
                    "checked": True,
                    "service": "Google Safe Browsing",
                    "status": "no_match",
                    "detail": "No active threat match found in Google Safe Browsing at this time.",
                }
            return {
                "checked": False,
                "service": "Google Safe Browsing",
                "status": "error",
                "detail": f"Google Safe Browsing returned HTTP {resp.status_code}.",
            }
    except Exception as exc:
        return {
            "checked": False,
            "service": "Google Safe Browsing",
            "status": "error",
            "detail": f"Live reputation check could not be completed ({type(exc).__name__}).",
        }


def analyze_url(raw_url: str) -> Dict:
    """Perform safe static analysis (+ optional reputation API check) without opening the URL."""
    url_to_parse = raw_url.strip()
    has_scheme = bool(re.match(r"^https?://", url_to_parse, re.IGNORECASE))
    parsed = urlparse(url_to_parse if has_scheme else f"http://{url_to_parse}")

    hostname = (parsed.hostname or "").lower()
    scheme = (parsed.scheme or "http").lower() if has_scheme else "unspecified"
    path = parsed.path or ""
    query = parsed.query or ""

    risk_points = 0
    flags: List[str] = []

    if not hostname:
        return {
            "url": raw_url,
            "hostname": "",
            "scheme": scheme,
            "risk_score": 0,
            "risk_level": "uncertain",
            "is_official": False,
            "flags": ["Could not reliably parse domain name from this URL."],
            "reputation_check": {
                "checked": False,
                "service": "Google Safe Browsing",
                "status": "unavailable",
                "detail": "Live URL reputation check skipped due to malformed URL.",
            },
            "note": "URL was NOT opened or visited.",
        }

    # Brand match / impersonation
    brand_check = _check_brand_impersonation(hostname)
    if brand_check["is_official"]:
        flags.append(f"Matches publicly known official domain of {brand_check['brand']} ({brand_check['official_domain']}).")
    elif brand_check["impersonated_brand"]:
        risk_points += 42
        flags.append(f"Possible brand impersonation of {brand_check['impersonated_brand']}: {brand_check['reason']}.")

    # IP address URL
    if _is_ip_host(hostname):
        risk_points += 38
        flags.append("Uses a raw IP address instead of a registered domain name (common in phishing/malware).")

    # '@' symbol credential/redirect trick
    if "@" in url_to_parse:
        risk_points += 30
        flags.append("Contains '@' symbol, which can obscure the actual destination website.")

    # Non-HTTPS
    if has_scheme and scheme == "http" and not brand_check["is_official"]:
        risk_points += 14
        flags.append("Uses unencrypted HTTP instead of HTTPS.")

    # Suspicious TLD
    matched_tld = next((t for t in SUSPICIOUS_TLDS if hostname.endswith(t)), None)
    if matched_tld and not brand_check["is_official"]:
        risk_points += 24
        flags.append(f"Uses a domain extension ({matched_tld}) frequently abused in scam and phishing sites.")

    # URL shortener
    host_no_www = hostname.lstrip("www.")
    if host_no_www in URL_SHORTENERS:
        risk_points += 22
        flags.append(f"Uses URL shortener '{host_no_www}', which hides the true destination address.")

    # Excessive subdomains
    sub_parts = host_no_www.split(".")
    if len(sub_parts) >= 4 and not brand_check["is_official"]:
        risk_points += 18
        flags.append(f"Contains an unusually deep subdomain structure ({len(sub_parts) - 2} subdomains).")

    # Excessive hyphens in domain
    if host_no_www.count("-") >= 3 and not brand_check["is_official"]:
        risk_points += 16
        flags.append("Contains multiple hyphens in the domain name, a common phishing pattern.")

    # Executable / APK download
    if path.lower().endswith((".apk", ".exe", ".scr", ".bat", ".zip")):
        risk_points += 28
        flags.append(f"Links directly to a downloadable file ({os.path.splitext(path)[1]}), which can carry malware.")

    # Suspicious keywords in domain/path
    combined = f"{hostname}{path}{query}".lower()
    matched_kw = [kw for kw in SUSPICIOUS_URL_KEYWORDS if kw in combined]
    if matched_kw and not brand_check["is_official"]:
        risk_points += min(24, len(matched_kw) * 6)
        flags.append(f"Contains high-risk keywords in URL: {', '.join(matched_kw[:5])}.")

    # Punycode internationalized domain
    if "xn--" in hostname:
        risk_points += 26
        flags.append("Uses encoded international characters (punycode), which can imitate legitimate domains.")

    # Very long URL
    if len(raw_url) > 100 and not brand_check["is_official"]:
        risk_points += 10
        flags.append("Unusually long URL length, often used to hide suspicious parameters.")

    # Optional live reputation check
    reputation = _check_safe_browsing(url_to_parse if has_scheme else f"http://{url_to_parse}")
    if reputation.get("status") == "malicious":
        risk_points = max(risk_points + 40, 88)
        flags.append(reputation["detail"])

    risk_score = max(0, min(100, risk_points))
    if brand_check["is_official"] and risk_score < 25:
        risk_level = "low"
    elif risk_score >= 55:
        risk_level = "high"
    elif risk_score >= 25:
        risk_level = "medium"
    else:
        risk_level = "low"

    return {
        "url": raw_url,
        "hostname": hostname,
        "scheme": scheme,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "is_official": brand_check["is_official"],
        "official_brand": brand_check["brand"],
        "impersonated_brand": brand_check["impersonated_brand"],
        "flags": flags,
        "reputation_check": reputation,
        "note": "Analyzed safely via static URL parsing. This link was NOT opened or visited.",
    }


def analyze_urls(urls: List[str]) -> List[Dict]:
    return [analyze_url(u) for u in urls]
