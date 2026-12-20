import json
import sqlite3
import base64
from concurrent.futures import ThreadPoolExecutor
import pytest
from app import dispatch, lambda_handler
from store import LocalStore
from engine import analyze, fingerprint

@pytest.fixture
def store(tmp_path):
    return LocalStore(str(tmp_path/"test.sqlite3"))

def body(content, input_type="sms"):
    return json.dumps({"content":content,"input_type":input_type})

def read(method,path,data=None,store=None):
    r=dispatch(method,path,data,store)
    return r["statusCode"],json.loads(r["body"])

SUSPICIOUS="Urgent! Claim your FREE Christmas voucher. Enter OTP at https://gift.example/claim?token=private-token"

def test_primary_flow(store):
    status,scan=read("POST","/analyze",body(SUSPICIOUS),store)
    assert status==200 and scan["risk"]=="high"
    status,first=read("POST","/report",body(SUSPICIOUS),store)
    assert status==200 and not first["duplicate"]
    status,second=read("POST","/report",body(SUSPICIOUS.replace("private-token","different-token")),store)
    assert status==200 and second["duplicate"]
    assert first["campaign"]["fingerprint"]==second["campaign"]["fingerprint"]
    assert second["campaign"]["report_count"]==2
    assert second["campaign"]["first_seen"]<=second["campaign"]["last_seen"]
    stats=read("GET","/stats",store=store)[1]
    assert stats["total_scans"]==1 and stats["high_risk"]==1 and stats["community_reports"]==2
    assert stats["risk_distribution"]["high"]==1
    campaigns=read("GET","/campaigns",store=store)[1]["campaigns"]
    assert campaigns[0]["verification"]=="community_reported"
    assert "private-token" not in json.dumps(campaigns)
    assert "gift.example" not in json.dumps(campaigns)
    with sqlite3.connect(store.path) as conn:
        assert "private-token" not in "\n".join(conn.iterdump())

def test_atomic_counts(store):
    result=analyze(SUSPICIOUS)
    fp=fingerprint(SUSPICIOUS)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda _:store.report(fp,result),range(20)))
    assert store.campaigns()[0]["report_count"]==20
    assert store.stats()["community_reports"]==20

@pytest.mark.parametrize("data",["{", "[]", '{"content":false}', '{"content":"x","input_type":"bad"}'])
def test_bad_json(store,data):
    assert read("POST","/analyze",data,store)[0]==400

def test_size_limit(store):
    assert read("POST","/analyze","a"*24001,store)[0]==413

def test_low_risk_report_rejected(store):
    assert read("POST","/report",body("Merry Christmas!"),store)[0]==400
    assert store.stats()["community_reports"]==0

def test_health_and_unknown(store,monkeypatch):
    monkeypatch.setenv("FROSTGUARD_MODE","local")
    assert read("GET","/health",store=store)[1]["mode"]=="local"
    assert read("GET","/unknown",store=store)[0]==404
    assert read("OPTIONS","/analyze",store=store)[0]==200

def test_lambda_event(monkeypatch,store):
    import app
    monkeypatch.setattr(app,"_store",store)
    event={"httpMethod":"POST","path":"/analyze","isBase64Encoded":True,"body":base64.b64encode(body(SUSPICIOUS).encode()).decode()}
    assert lambda_handler(event,None)["statusCode"]==200
