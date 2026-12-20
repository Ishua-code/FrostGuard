"""Deterministic, offline heuristic scoring. Never performs DNS or HTTP requests."""
from __future__ import annotations

import hashlib
import ipaddress
import re
import unicodedata
from urllib.parse import urlsplit

VERSION = "1.0.0"
MAX_CONTENT = 4000
INPUT_TYPES = {"auto", "url", "sms", "whatsapp", "email", "offer", "qr"}
URL_RE = re.compile(r"(?i)(?:https?://|hxxps?://|www\.)[^\s<>\x22\x27]+")
BARE_RE = re.compile(r"(?i)^(?:[\w\-]+\.)+[\w\-]{2,}(?:[:/?#][^\s]*)?$")
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "is.gd", "ow.ly", "cutt.ly", "rb.gy"}
BRANDS = {"amazon": ("amazon.com", "amazon.in"), "flipkart": ("flipkart.com",),
          "dhl": ("dhl.com",), "fedex": ("fedex.com",), "ups": ("ups.com",),
          "indiapost": ("indiapost.gov.in",), "paypal": ("paypal.com",),
          "microsoft": ("microsoft.com",), "apple": ("apple.com",)}

# One contribution per signal, no matter how many URLs or repeats match.
RULES = {
    "urgency": (15, "Artificial urgency", "Pressure to act immediately can discourage independent checks."),
    "reward": (20, "Unrealistic reward", "Unexpected prizes or free gift vouchers can be used as bait."),
    "credentials": (35, "Sensitive information request", "Requests to share credentials, OTPs or payment details create exposure."),
    "brand": (22, "Possible brand impersonation", "A hostname resembles a known brand but is outside its configured official domains."),
    "ip_url": (22, "IP address URL", "A direct IP address hides the organization normally visible in a domain name."),
    "unicode": (14, "Unicode or Punycode domain", "Internationalized domains can be legitimate, but visually similar letters may obscure identity."),
    "subdomains": (16, "Misleading hostname", "Several labels or brand-like labels before another domain can obscure the actual destination."),
    "shortener": (12, "Shortened link", "The final destination is not visible; FrostGuard does not expand links."),
    "obfuscation": (20, "Obfuscated link", "Encoding, defanging, user-info or unusual characters may conceal a destination."),
    "malformed": (12, "Unusual or malformed URL", "The destination could not be parsed reliably, or uses an unexpected scheme."),
    "festive_offer": (16, "Festive offer pattern", "A seasonal offer combines large discounts or free rewards with solicitation."),
    "delivery": (22, "Delivery impersonation pattern", "Delivery problems combined with a payment or information request are a common scam pattern."),
    "qr_payment": (32, "QR payment request", "A payment QR or collect request can authorize money movement; verify the recipient."),
    "charity": (16, "Unverified charity solicitation", "Urgent or unusual payment requests framed as donations deserve verification."),
    "payment": (20, "Unexpected payment request", "A fee or transfer requested to unlock a reward or resolve an issue is suspicious."),
}
WEIGHTS = {k: v[0] for k, v in RULES.items()}

def matches(pattern, text):
    return bool(re.search(pattern, text, re.I))

def normalized(text):
    return unicodedata.normalize("NFKC", text).casefold()

def validate(content, input_type="auto"):
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Enter a message, link or decoded QR content.")
    if len(content) > MAX_CONTENT:
        raise ValueError(f"Content must be at most {MAX_CONTENT} characters.")
    if not isinstance(input_type, str) or input_type not in INPUT_TYPES:
        raise ValueError("Unsupported input type.")
    if "\x00" in content:
        raise ValueError("Content contains unsupported characters.")
    return content.strip()

def extract_urls(content, input_type):
    original = content.strip()
    # Defanged links are analyzed as text only; no network requests are made.
    fixed = re.sub(r"\[\.\]|\(\.\)", ".", original)
    found = URL_RE.findall(fixed)
    if not found and (input_type == "url" or BARE_RE.fullmatch(fixed)):
        found = [fixed]
    return list(dict.fromkeys(x.rstrip(".,;!)") for x in found))[:30]

def analyze(content: str, input_type: str = "auto", weights=None):
    content = validate(content, input_type)
    text = normalized(content)
    active = set()
    def add(k): active.add(k)

    urgent = matches(r"\b(?:act now|urgent(?:ly)?|immediately|last chance|expires? (?:today|in \d+)|within \d+ (?:minutes?|hours?)|limited time|final notice|account (?:will be )?(?:blocked|suspended))\b", text)
    gift = matches(r"\b(?:gift cards?|vouchers?|giveaways?|prizes?|rewards?|lottery|jackpot|cashback|winnings?)\b", text)
    bait = matches(r"\b(?:claim|won|winner|free|guaranteed|selected|congratulations|unlock|redeem)\b", text)
    festive = matches(r"\b(?:christmas|xmas|new year(?:'s)?|festive|holiday|winter|santa|boxing day)\b", text)
    payment = matches(r"\b(?:pay|send|transfer|deposit)\b.{0,40}\b(?:fee|rs\.?|inr|usd|\d+|money|amount|payment|upi)\b|\b(?:payment|processing|delivery|shipping|redelivery|activation) fee\b", text)
    request = matches(r"\b(?:share|send|enter|provide|submit|confirm|verify|reply with|update)\b.{0,65}\b(?:otp|one.time password|password|passcode|card (?:number|details)|cvv|pin|bank details|login credentials)\b", text)
    # Explicit safety advice should not trigger sensitive-request matches on its own.
    warning = matches(r"\b(?:never|do not|don't|not to)\s+(?:share|send|enter|provide|submit|confirm|verify|reply with|update)\b", text)
    if warning:
        redacted = re.sub(r"\b(?:never|do not|don't|not to)\s+(?:share|send|enter|provide|submit|confirm|verify|reply with|update)\b[^.!?;\n]*", "", text)
        request = matches(r"\b(?:share|send|enter|provide|submit|confirm|verify|reply with|update)\b.{0,65}\b(?:otp|password|passcode|card (?:number|details)|cvv|pin|bank details|login credentials)\b", redacted)
    delivery = matches(r"\b(?:parcel|package|delivery|courier|shipment|tracking|fedex|dhl|india post)\b", text)
    delivery_issue = matches(r"\b(?:failed|held|blocked|address|undelivered|missed|reschedule|customs|redelivery)\b", text)
    charity = matches(r"\b(?:charity|donate|donation|fundraiser|relief fund)\b", text)
    qr_payment = matches(r"(?:upi://(?:pay|collect)|paytm://|\b(?:scan|scanning)\b.{0,40}\bqr\b.{0,60}\b(?:pay|receive|money|refund|cashback)\b|\bqr\b.{0,60}\b(?:payment|collect request)\b)", text)
    discount = matches(r"\b(?:[789]\d|100)\s*%\s*(?:off|discount)|\b(?:everything free|exclusive deal|flash sale)\b", text)
    if urgent: add("urgency")
    if gift and bait: add("reward")
    if request: add("credentials")
    if payment and (gift or delivery or urgent or charity): add("payment")
    if festive and ((gift and bait) or (discount and (urgent or bait or payment))): add("festive_offer")
    if delivery and delivery_issue and (payment or request or urgent): add("delivery")
    if qr_payment: add("qr_payment")
    if charity and (urgent or payment or qr_payment): add("charity")
    if re.search(r"(?i)hxxps?://|\[\.\]|\(\.\)", content): add("obfuscation")

    urls = extract_urls(content, input_type)
    for raw in urls:
        try:
            candidate = re.sub(r"^hxxp", "http", raw, flags=re.I)
            if "://" not in candidate:
                candidate = "https://" + candidate
            parsed = urlsplit(candidate)
            host = (parsed.hostname or "").rstrip(".").casefold()
            if not host or parsed.scheme not in {"http", "https"} or any(c.isspace() for c in host):
                add("malformed")
                continue
            # Access port to catch malformed ports.
            _ = parsed.port
            if parsed.username is not None or parsed.password is not None or re.search(r"%[0-9a-f]{2}", host, re.I) or "\\" in raw or len(raw) > 250 or len(re.findall(r"%[0-9a-f]{2}", raw, re.I)) >= 5:
                add("obfuscation")
            if "xn--" in host or any(ord(c) > 127 for c in host): add("unicode")
            try:
                ipaddress.ip_address(host)
                add("ip_url")
            except ValueError:
                if re.fullmatch(r"(?:0x[0-9a-f]+|\d+)(?:\.(?:0x[0-9a-f]+|\d+))*", host, re.I):
                    add("ip_url"); add("obfuscation")
                elif "." not in host or not all(part and len(part) <= 63 and not part.startswith("-") and not part.endswith("-") for part in host.split(".")):
                    add("malformed")
            if host in SHORTENERS: add("shortener")
            for brand, official in BRANDS.items():
                # Restrict to hostname; do not claim to validate identity of a message sender.
                if brand in host and not any(host == d or host.endswith("." + d) for d in official):
                    add("brand")
            labels = host.split(".")
            if len(labels) >= 5 or (len(labels) >= 3 and any(x in labels[:-2] for x in BRANDS)):
                add("subdomains")
        except (ValueError, UnicodeError):
            add("malformed")
    if input_type == "url" and not urls: add("malformed")

    categories = []
    if qr_payment: categories.append("QR payment scams")
    if "delivery" in active: categories.append("Delivery impersonation")
    if charity and "charity" in active: categories.append("Charity impersonation")
    if gift and bait and matches(r"\b(?:christmas|xmas|santa)\b", text): categories.append("Christmas gift voucher scams")
    if gift and bait and matches(r"\bnew year\b", text): categories.append("New Year giveaway scams")
    if festive and discount and "festive_offer" in active: categories.append("Fake festive shopping offers")
    configured = {**WEIGHTS, **(weights or {})}
    indicators = [{"id": k, "label": RULES[k][1], "contribution": max(0, min(100, int(configured[k]))),
                   "explanation": RULES[k][2], "type": "heuristic"} for k in RULES if k in active]
    score = min(100, sum(i["contribution"] for i in indicators))
    risk = "high" if score >= 55 else "caution" if score >= 25 else "low"
    if not categories: categories.append("Generic phishing" if score >= 25 else "No scam pattern detected")
    actions = ["Do not share OTPs, passwords or payment information.", "Verify the sender or offer through a known official channel, not a link in the message."]
    if urls: actions.append("Do not open the submitted link until you have independently verified it.")
    if qr_payment: actions.append("Check the payee and amount in your payment app; never scan a code to receive money without understanding the transaction.")
    if risk == "high": actions.insert(0, "Pause and avoid payment or interaction. Report the campaign if appropriate.")
    return {"score": score, "risk": risk, "categories": categories, "indicators": indicators,
            "actions": actions, "limitations": ["Heuristic assessment only; not a confirmed malicious verdict.",
            "No destination is visited, DNS resolved, or reputation service queried.",
            "A low score does not guarantee safety. Sender identity and site ownership are not verified."],
            "engine_version": VERSION, "url_count": len(urls)}

def fingerprint(content, input_type="auto"):
    """Hash normalized, redacted text + host-only URLs; persist only the digest."""
    text = normalized(validate(content, input_type))
    text = re.sub(r"\[\.\]|\(\.\)", ".", text)
    def host_only(m):
        try:
            p = urlsplit(re.sub(r"^hxxp", "http", m.group(), flags=re.I) if "://" in m.group() else "https://" + m.group())
            return " url:" + (p.hostname or "unknown") + " "
        except ValueError:
            return " url:unknown "
    text = URL_RE.sub(host_only, text)
    text = re.sub(r"(?i)\b(?:upi|paytm)://[^\s]+", "payment-qr", text)
    if input_type == "url" and not URL_RE.search(normalized(content)):
        try:
            p = urlsplit("https://" + text)
            text = "url:" + (p.hostname or "unknown")
        except ValueError:
            text = "url:unknown"
    text = re.sub(r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b", "[email]", text)
    text = re.sub(r"\b(?:otp|password|passcode|cvv|pin)\s*[:=]\s*\S+", "[secret]", text)
    text = re.sub(r"\d+", "#", text)
    text = " ".join(text.split())
    return hashlib.sha256(text.encode()).hexdigest()
