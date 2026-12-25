"""
Sender verification engine for MEIKANN.
Separates format validation, official contact matching, domain authentication (SPF/DMARC/DKIM),
and local reputation checks. Never claims ownership of a phone/email without reliable evidence,
and never treats an unreported sender as safe.
"""

import json
import os
import re
from typing import Dict, List, Optional

import dns.resolver
import phonenumbers
from phonenumbers import carrier, geocoder

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_DB_PATH = os.path.join(BASE_DIR, "data", "reference_db.json")

with open(REF_DB_PATH, "r", encoding="utf-8") as f:
    REF_DB = json.load(f)

OFFICIAL_BRANDS = REF_DB.get("official_brands", [])
REPORTED_PHONES = REF_DB.get("reported_phones", [])
REPORTED_EMAILS = REF_DB.get("reported_emails", [])
FREE_EMAIL_PROVIDERS = set(REF_DB.get("free_email_providers", []))
SUSPICIOUS_TLDS = set(REF_DB.get("suspicious_tlds", []))

EMAIL_FORMAT_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
COMMON_DKIM_SELECTORS = ["default", "google", "selector1", "selector2", "k1", "s1", "mail"]


def _digits_only(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def _detect_claimed_brands(text: str) -> List[Dict]:
    if not text:
        return []
    low = text.lower()
    matched = []
    for brand in OFFICIAL_BRANDS:
        if any(alias.lower() in low for alias in brand.get("aliases", [])):
            matched.append(brand)
    return matched


def verify_phone(raw_phone: str, message_text: str = "", default_region: str = "IN") -> Dict:
    digits = _digits_only(raw_phone)
    parsed = None
    valid_format = False
    country_code = None
    region = None
    line_carrier = None
    e164 = None

    try:
        parsed = phonenumbers.parse(raw_phone, default_region)
        valid_format = phonenumbers.is_valid_number(parsed) or phonenumbers.is_possible_number(parsed)
        country_code = f"+{parsed.country_code}" if parsed.country_code else None
        region = geocoder.description_for_number(parsed, "en") or None
        line_carrier = carrier.name_for_number(parsed, "en") or None
        if valid_format:
            e164 = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except Exception:
        valid_format = False

    normalized_candidates = {digits}
    if e164:
        normalized_candidates.add(_digits_only(e164))
        normalized_candidates.add(e164)
    if len(digits) == 10:
        normalized_candidates.add(f"+91{digits}")
        normalized_candidates.add(f"91{digits}")

    # 1. Check reported-number reference DB
    reported_match = None
    for entry in REPORTED_PHONES:
        entry_digits = _digits_only(entry["number"])
        if entry["number"] in normalized_candidates or entry_digits in normalized_candidates or (len(digits) >= 10 and entry_digits.endswith(digits[-10:])):
            reported_match = entry
            break

    # 2. Check official business contact reference DB
    official_match = None
    for brand in OFFICIAL_BRANDS:
        for op in brand.get("official_phones", []):
            op_digits = _digits_only(op)
            if op in normalized_candidates or op_digits in normalized_candidates:
                official_match = {"brand": brand["name"], "official_number": op}
                break
        if official_match:
            break
        for short in brand.get("official_short_numbers", []):
            if digits == _digits_only(short):
                official_match = {"brand": brand["name"], "official_number": short}
                break
        if official_match:
            break

    # Determine overall status (strictly honest, never assumes unreported = safe)
    if reported_match:
        status = "Reported"
        reputation_note = (
            f"Matched a reported entry in the local reference database: "
            f"{reported_match['category']} ({reported_match['report_count']} reports). "
            f"Source: {reported_match['source']}."
        )
    elif official_match:
        status = "Verified Match"
        reputation_note = (
            f"Matches a publicly published official contact for {official_match['brand']} "
            f"({official_match['official_number']}). Note: Always dial the number directly from "
            f"an official website or bank card—never rely solely on caller ID or text claims."
        )
    elif not valid_format and len(digits) < 4:
        status = "Unable to Check"
        reputation_note = "Insufficient or malformed digits to perform a reliable verification check."
    else:
        status = "Unverified"
        reputation_note = (
            "No official business match or local scam report was found. "
            "Being unreported does NOT mean this number is safe or genuine."
        )

    # Check if message claims a major brand while using a non-official mobile number
    claimed_brands = _detect_claimed_brands(message_text)
    impersonation_warning = None
    if claimed_brands and not official_match and valid_format:
        brand_names = ", ".join(b["name"] for b in claimed_brands[:2])
        impersonation_warning = (
            f"The message mentions {brand_names}, but this number does not match "
            f"the publicly listed official contact numbers in MEIKANN's reference database."
        )

    return {
        "type": "phone",
        "value": raw_phone,
        "e164": e164,
        "status": status,
        "checks": {
            "format_validation": {
                "valid": valid_format,
                "country_code": country_code,
                "region": region or "Unknown",
                "carrier": line_carrier or "Unavailable",
                "detail": "Valid phone number format." if valid_format else "Could not validate as a standard phone number format.",
            },
            "official_contact_match": {
                "matched": official_match is not None,
                "brand": official_match["brand"] if official_match else None,
                "detail": (
                    f"Matches published official number for {official_match['brand']}."
                    if official_match
                    else "Not found in published official contact reference database."
                ),
            },
            "reputation_check": {
                "reported": reported_match is not None,
                "source": "MEIKANN Local Reference Database (not a live telecom/national registry)",
                "detail": reputation_note,
            },
        },
        "impersonation_warning": impersonation_warning,
        "disclaimer": (
            "MEIKANN does not identify individual phone owners and does not treat unreported numbers as safe."
        ),
    }


def _dns_txt_records(name: str, timeout: float = 2.5) -> Optional[List[str]]:
    resolver = dns.resolver.Resolver()
    resolver.lifetime = timeout
    resolver.timeout = timeout
    try:
        answers = resolver.resolve(name, "TXT")
        records = []
        for rdata in answers:
            txt = "".join(part.decode("utf-8", errors="ignore") if isinstance(part, bytes) else str(part) for part in rdata.strings)
            records.append(txt)
        return records
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return []
    except Exception:
        return None


def _check_domain_mx(domain: str, timeout: float = 2.5) -> Optional[bool]:
    resolver = dns.resolver.Resolver()
    resolver.lifetime = timeout
    resolver.timeout = timeout
    try:
        answers = resolver.resolve(domain, "MX")
        return len(answers) > 0
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return False
    except Exception:
        return None


def verify_email(raw_email: str, message_text: str = "") -> Dict:
    email = raw_email.strip().lower()
    valid_format = bool(EMAIL_FORMAT_RE.match(email))
    domain = email.split("@", 1)[1] if "@" in email else ""

    if not valid_format or not domain:
        return {
            "type": "email",
            "value": raw_email,
            "domain": domain,
            "status": "Unable to Check",
            "checks": {
                "format_validation": {"valid": False, "detail": "Invalid email address syntax."},
                "official_contact_match": {"matched": False, "brand": None, "detail": "Skipped due to invalid format."},
                "domain_authentication": {"status": "unavailable", "spf": None, "dmarc": None, "dkim": None, "mx": None},
                "reputation_check": {"reported": False, "detail": "Could not verify due to invalid format."},
            },
            "impersonation_warning": None,
            "disclaimer": "Valid syntax or DNS authentication does not guarantee a sender is genuine.",
        }

    # 1. Check reported emails reference DB
    reported_match = next(
        (entry for entry in REPORTED_EMAILS if entry["email"].lower() == email),
        None,
    )

    # 2. Official domain match
    official_match = None
    for brand in OFFICIAL_BRANDS:
        for od in brand.get("official_domains", []):
            od_l = od.lower()
            if domain == od_l or domain.endswith("." + od_l):
                official_match = {"brand": brand["name"], "official_domain": od_l}
                break
        if official_match:
            break

    # 3. Domain impersonation check against claimed brands in message OR inside domain name
    claimed_brands = _detect_claimed_brands(message_text)
    impersonation_warning = None
    is_free_provider = domain in FREE_EMAIL_PROVIDERS
    has_suspicious_tld = any(domain.endswith(t) for t in SUSPICIOUS_TLDS)

    if not official_match:
        for brand in claimed_brands:
            expected = ", ".join(brand["official_domains"])
            if is_free_provider:
                impersonation_warning = (
                    f"Message mentions {brand['name']}, yet the email uses a free public provider "
                    f"('{domain}') instead of an official domain ({expected})."
                )
            else:
                impersonation_warning = (
                    f"Message mentions {brand['name']}, yet the email domain '{domain}' does not match "
                    f"its known official domains ({expected}). Possible impersonation."
                )
            break

        if not impersonation_warning:
            for brand in OFFICIAL_BRANDS:
                for od in brand.get("official_domains", []):
                    label = od.split(".")[0].lower()
                    if len(label) >= 3 and label in domain and domain != od.lower():
                        impersonation_warning = (
                            f"Email domain '{domain}' contains '{label}' outside the official domain "
                            f"'{od}' ({brand['name']}). Possible domain impersonation."
                        )
                        break
                if impersonation_warning:
                    break

    # 4. Real DNS lookups for MX, SPF, DMARC, and common DKIM selectors
    mx_exists = _check_domain_mx(domain)
    root_txt = _dns_txt_records(domain)
    dmarc_txt = _dns_txt_records(f"_dmarc.{domain}")

    spf_record = None
    if root_txt is not None:
        spf_record = next((r for r in root_txt if r.lower().startswith("v=spf1")), None)

    dmarc_record = None
    if dmarc_txt is not None:
        dmarc_record = next((r for r in dmarc_txt if r.lower().startswith("v=dmarc1")), None)

    dkim_selector_found = None
    dns_available = (root_txt is not None) or (dmarc_txt is not None) or (mx_exists is not None)
    if dns_available:
        for sel in COMMON_DKIM_SELECTORS:
            dkim_txt = _dns_txt_records(f"{sel}._domainkey.{domain}", timeout=1.5)
            if dkim_txt:
                if any("v=dkim1" in r.lower() or "k=rsa" in r.lower() for r in dkim_txt):
                    dkim_selector_found = sel
                    break

    if not dns_available:
        auth_status = "unavailable"
        auth_detail = "Live DNS authentication lookup was unavailable (network/resolver timeout)."
    else:
        auth_status = "checked"
        found_items = []
        if spf_record:
            found_items.append("SPF")
        if dmarc_record:
            found_items.append("DMARC")
        if dkim_selector_found:
            found_items.append(f"DKIM ({dkim_selector_found})")
        if found_items:
            auth_detail = f"Published DNS records found: {', '.join(found_items)}. Note: DNS records alone do NOT guarantee the message is genuine."
        else:
            auth_detail = "No SPF, DMARC, or common-selector DKIM records found for this domain."

    # Determine overall status
    if reported_match:
        status = "Reported"
        rep_detail = (
            f"Matched a reported entry in the local reference database: "
            f"{reported_match['category']} ({reported_match['report_count']} reports). "
            f"Source: {reported_match['source']}."
        )
    elif official_match:
        status = "Verified Match"
        rep_detail = (
            f"Domain '{domain}' matches a publicly known official domain of {official_match['brand']}. "
            f"Note: Email headers can still be spoofed; check the full headers and never share secrets."
        )
    elif not dns_available and not impersonation_warning:
        status = "Unable to Check"
        rep_detail = "DNS verification services were unavailable and no local reference match was found."
    else:
        status = "Unverified"
        rep_detail = (
            "No official domain match or local scam report was found. "
            "An unreported email address or valid SPF/DMARC record does NOT guarantee the sender is trustworthy."
        )

    return {
        "type": "email",
        "value": raw_email,
        "domain": domain,
        "status": status,
        "is_free_provider": is_free_provider,
        "has_suspicious_tld": has_suspicious_tld,
        "checks": {
            "format_validation": {
                "valid": True,
                "detail": "Email syntax is valid. Format validity does not prove authenticity.",
            },
            "official_contact_match": {
                "matched": official_match is not None,
                "brand": official_match["brand"] if official_match else None,
                "detail": (
                    f"Matches known official domain for {official_match['brand']}."
                    if official_match
                    else "Domain is not in MEIKANN's list of official institutional domains."
                ),
            },
            "domain_authentication": {
                "status": auth_status,
                "mx_record": mx_exists,
                "spf_present": bool(spf_record) if root_txt is not None else None,
                "spf_record": spf_record,
                "dmarc_present": bool(dmarc_record) if dmarc_txt is not None else None,
                "dmarc_record": dmarc_record,
                "dkim_present": bool(dkim_selector_found) if dns_available else None,
                "dkim_selector": dkim_selector_found,
                "detail": auth_detail,
            },
            "reputation_check": {
                "reported": reported_match is not None,
                "source": "MEIKANN Local Reference Database",
                "detail": rep_detail,
            },
        },
        "impersonation_warning": impersonation_warning,
        "disclaimer": (
            "A valid email format or SPF/DMARC/DKIM record does NOT guarantee that the sender is genuine."
        ),
    }


def verify_senders(phones: List[str], emails: List[str], message_text: str = "") -> Dict:
    phone_results = [verify_phone(p, message_text) for p in phones]
    email_results = [verify_email(e, message_text) for e in emails]
    return {
        "phones": phone_results,
        "emails": email_results,
        "total_checked": len(phone_results) + len(email_results),
    }
