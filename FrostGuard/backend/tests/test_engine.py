import json
from pathlib import Path
import pytest
from engine import analyze, fingerprint

@pytest.mark.parametrize("content", [
    "Merry Christmas! Happy holidays.",
    "Never share your OTP or password with anyone.",
    "Your parcel was delivered successfully.",
    "Christmas sale: 20% off books.",
    "https://www.amazon.in",
])
def test_benign(content):
    result = analyze(content)
    assert result["risk"] == "low"
    assert result["limitations"]

def test_christmas_voucher():
    r=analyze("Congratulations! Claim your FREE Christmas gift voucher now. Act now and enter your OTP at https://amazon-gift.example/claim","sms")
    assert r["risk"]=="high"
    assert "Christmas gift voucher scams" in r["categories"]
    assert {"reward","credentials","brand"} <= {x["id"] for x in r["indicators"]}

def test_delivery():
    r=analyze("Urgent! Parcel delivery failed. Pay a redelivery fee of Rs 49 within 2 hours.")
    assert "Delivery impersonation" in r["categories"]
    assert r["risk"]=="high"

def test_obfuscated():
    r=analyze("hxxps://amazon[.]account[.]signin[.]example","url")
    assert {"obfuscation","brand"} <= {x["id"] for x in r["indicators"]}

@pytest.mark.parametrize("url",["https://café.example","https://xn--caf-dma.example"])
def test_unicode(url):
    r=analyze(url,"url")
    assert "unicode" in {i["id"] for i in r["indicators"]}
    assert r["risk"]=="low" # internationalized alone is not enough for suspicion
    assert r["categories"]==["No scam pattern detected"]

@pytest.mark.parametrize("value",["", "  ", None, 42, "a"*4001, "a\x00b"])
def test_invalid_input(value):
    with pytest.raises(ValueError): analyze(value)

@pytest.mark.parametrize("url",["https://[not-an-ip", "https://example.org:bad","https://","not a URL"])
def test_malformed(url):
    assert "malformed" in {i["id"] for i in analyze(url,"url")["indicators"]}

def test_dedup_and_boundaries():
    content="Urgent! Free Christmas gift voucher. Enter OTP at https://amazon-gift.example"
    r=analyze(content)
    repeated=analyze((content+" ")*5)
    assert r["score"]==repeated["score"]==100
    assert len({i["id"] for i in r["indicators"]})==len(r["indicators"])
    assert analyze("Plain text")["score"]==0

def test_configurable_weights():
    r=analyze("Act now",weights={"urgency":55})
    assert r["score"]==55 and r["risk"]=="high"
    assert analyze("Act now",weights={"urgency":-5})["score"]==0

def test_fingerprint_ignores_query_and_digits():
    a=fingerprint("Urgent claim voucher at https://gift.example/claim?token=secret1; code 12345")
    b=fingerprint("Urgent claim voucher at https://gift.example/claim?token=secret2; code 99999")
    assert a==b and len(a)==64

def test_official_brand_hostname():
    assert "brand" not in {i["id"] for i in analyze("https://www.amazon.com/deals","url")["indicators"]}
    assert "brand" in {i["id"] for i in analyze("https://amazon.com.account.example","url")["indicators"]}

def test_ip_url():
    assert "ip_url" in {i["id"] for i in analyze("https://192.0.2.2/pay","url")["indicators"]}

def test_qr_payment():
    r=analyze("upi://collect?pa=demo@example&am=1000", "qr")
    assert "QR payment scams" in r["categories"] and r["score"]>=25
