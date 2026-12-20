"""End-to-end frontend proxy / Python API smoke. Run against fresh local test DB."""
import json
import os
import urllib.request
BASE=os.getenv("FROSTGUARD_FRONTEND_URL","http://localhost:3000")
def request(endpoint, payload=None):
    data=None if payload is None else json.dumps(payload).encode()
    with urllib.request.urlopen(urllib.request.Request(BASE+"/api/frost/"+endpoint,data=data,headers={"Content-Type":"application/json"}),timeout=20) as r:
        return json.load(r)
health=request("health")
assert health["status"]=="ok" and health["mode"]=="local",health
initial=request("stats")
text={"content":"Congratulations! Claim your FREE Christmas gift voucher. Act now and enter OTP at https://amazon-gift.example/claim?token=private","input_type":"sms"}
risk=request("analyze",text)
assert risk["risk"]=="high" and risk["score"]>=55
first=request("report",text)["campaign"]
second=request("report",{**text,"content":text["content"].replace("private","other")})
assert second["duplicate"] and second["campaign"]["fingerprint"]==first["fingerprint"] and second["campaign"]["report_count"]==first["report_count"]+1
benign=request("analyze",{"content":"Merry Christmas!","input_type":"sms"})
assert benign["risk"]=="low"
qr=request("analyze",{"content":"upi://collect?pa=synthetic@example.invalid&am=1000&tn=demo","input_type":"qr"})
assert "QR payment scams" in qr["categories"]
stats=request("stats")
assert stats["total_scans"]==initial["total_scans"]+3
assert stats["high_risk"]==initial["high_risk"]+1
assert stats["community_reports"]==initial["community_reports"]+2
assert stats["risk_distribution"]["low"]==initial["risk_distribution"]["low"]+1
assert stats["risk_distribution"]["caution"]==initial["risk_distribution"]["caution"]+1
campaigns=request("campaigns")["campaigns"]
assert any(c["fingerprint"]==first["fingerprint"] and c["verification"]=="community_reported" for c in campaigns)
assert "private" not in json.dumps(campaigns)
for path,title in [("/","Celebrate the season."),("/scanner","Universal scam scanner"),("/dashboard","Threat intelligence"),("/community","Community Shield"),("/about","AWS serverless architecture")]:
    with urllib.request.urlopen(BASE+path,timeout=20) as r:
        assert r.status==200 and title in r.read().decode(), path
    print("PASS rendered route",path)
print("PASS health, analyze, anonymous reporting, duplicate update, QR classification, stats and campaigns via Next.js proxy")
print("Observed scan counts:",json.dumps(stats))
