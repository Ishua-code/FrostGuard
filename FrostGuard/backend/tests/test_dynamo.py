"""Offline, in-process DynamoDB API emulator tests (not live AWS)."""
import boto3
from moto import mock_aws
from store import DynamoStore
from engine import analyze, fingerprint

@mock_aws
def test_dynamo_transactions_and_recent_campaigns(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION","us-east-1")
    ddb=boto3.client("dynamodb",region_name="us-east-1")
    ddb.create_table(TableName="campaigns",BillingMode="PAY_PER_REQUEST",
        KeySchema=[{"AttributeName":"fingerprint","KeyType":"HASH"}],
        AttributeDefinitions=[{"AttributeName":"fingerprint","AttributeType":"S"},{"AttributeName":"scope","AttributeType":"S"},{"AttributeName":"last_seen","AttributeType":"S"}],
        GlobalSecondaryIndexes=[{"IndexName":"RecentCampaigns","KeySchema":[{"AttributeName":"scope","KeyType":"HASH"},{"AttributeName":"last_seen","KeyType":"RANGE"}],"Projection":{"ProjectionType":"ALL"}}])
    ddb.create_table(TableName="stats",BillingMode="PAY_PER_REQUEST",
        KeySchema=[{"AttributeName":"key","KeyType":"HASH"}],AttributeDefinitions=[{"AttributeName":"key","AttributeType":"S"}])
    store=DynamoStore("campaigns","stats")
    content="Act now! Claim your FREE Christmas gift voucher and enter OTP at https://gift.example/claim?secret=abc"
    result=analyze(content,"sms")
    store.scan(result)
    fp=fingerprint(content)
    first=store.report(fp,result)
    second=store.report(fp,result)
    assert first["report_count"]==1 and second["report_count"]==2
    assert first["fingerprint"]==second["fingerprint"] and first["first_seen"]==second["first_seen"]
    assert store.stats()["total_scans"]==1 and store.stats()["high_risk"]==1 and store.stats()["community_reports"]==2
    assert store.campaigns()[0]["report_count"]==2
    assert store.campaigns()[0]["high_risk_reports"]==2
    assert "secret" not in str(ddb.scan(TableName="campaigns"))
