"""SQLite local storage and DynamoDB cloud storage. No raw user content."""
import os
import sqlite3
from datetime import datetime, timezone
from contextlib import closing

def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

def empty_stats():
    return {"total_scans": 0, "high_risk": 0, "community_reports": 0, "risk_distribution": {"low": 0, "caution": 0, "high": 0}, "categories": {}}

class LocalStore:
    def __init__(self, path):
        self.path = path
        with closing(self.connect()) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS counters (key TEXT PRIMARY KEY, value INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS campaigns (fingerprint TEXT PRIMARY KEY, category TEXT NOT NULL, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL, report_count INTEGER NOT NULL, score_sum INTEGER NOT NULL, high_count INTEGER NOT NULL);
            """)
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db
    @staticmethod
    def increment(db, key, amount=1):
        db.execute("INSERT INTO counters VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=value+excluded.value", (key, amount))
    def scan(self, result):
        with closing(self.connect()) as db, db:
            self.increment(db, "total_scans")
            self.increment(db, "risk:" + result["risk"])
            if result["risk"] == "high": self.increment(db, "high_risk")
            for category in result["categories"]: self.increment(db, "category:" + category)
    def report(self, fp, result):
        stamp = now()
        with closing(self.connect()) as db, db:
            db.execute("""INSERT INTO campaigns VALUES (?,?,?,?,1,?,?) ON CONFLICT(fingerprint) DO UPDATE SET
                last_seen=excluded.last_seen,report_count=report_count+1,score_sum=score_sum+excluded.score_sum,high_count=high_count+excluded.high_count""",
                (fp, result["categories"][0], stamp, stamp, result["score"], int(result["risk"] == "high")))
            self.increment(db, "community_reports")
            row = db.execute("SELECT * FROM campaigns WHERE fingerprint=?", (fp,)).fetchone()
        return public_campaign(dict(row))
    def campaigns(self):
        with closing(self.connect()) as db:
            rows = db.execute("SELECT * FROM campaigns ORDER BY last_seen DESC LIMIT 50").fetchall()
        return [public_campaign(dict(row)) for row in rows]
    def stats(self):
        with closing(self.connect()) as db:
            counters = dict(db.execute("SELECT key,value FROM counters").fetchall())
        return stats_from(counters)

def public_campaign(row):
    count = int(row["report_count"])
    return {"fingerprint": row["fingerprint"], "category": row["category"], "first_seen": row["first_seen"], "last_seen": row["last_seen"],
            "report_count": count, "average_risk": round(int(row["score_sum"])/count, 1), "high_risk_reports": int(row["high_count"]), "verification": "community_reported"}

def stats_from(counters):
    result = empty_stats()
    for k, v in counters.items():
        if k in ("total_scans", "high_risk", "community_reports"): result[k] = int(v)
        elif k.startswith("risk:"): result["risk_distribution"][k[5:]] = int(v)
        elif k.startswith("category:"): result["categories"][k[9:]] = int(v)
    return result

class DynamoStore:
    def __init__(self, campaign_table, stats_table):
        import boto3
        self.campaign_table = campaign_table
        self.stats_table = stats_table
        self.client = boto3.client("dynamodb")
        self.resource = boto3.resource("dynamodb")
    def _counter(self, key, value=1):
        return {"Update": {"TableName": self.stats_table, "Key": {"key": {"S": key}}, "UpdateExpression": "ADD #v :n",
                           "ExpressionAttributeNames": {"#v": "value"}, "ExpressionAttributeValues": {":n": {"N": str(value)}}}}
    def scan(self, result):
        keys = ["total_scans", "risk:" + result["risk"]]
        if result["risk"] == "high": keys.append("high_risk")
        keys.extend("category:" + category for category in result["categories"])
        self.client.transact_write_items(TransactItems=[self._counter(k) for k in keys])
    def report(self, fp, result):
        stamp = now()
        self.client.transact_write_items(TransactItems=[
            {"Update": {"TableName": self.campaign_table, "Key": {"fingerprint": {"S": fp}},
             "UpdateExpression": "SET first_seen=if_not_exists(first_seen,:t), last_seen=:t, #category=if_not_exists(#category,:c), #scope=if_not_exists(#scope,:scope) ADD report_count :one, score_sum :s, high_count :h",
             "ExpressionAttributeNames": {"#category": "category", "#scope": "scope"}, "ExpressionAttributeValues": {":scope": {"S": "COMMUNITY"}, ":t": {"S": stamp}, ":c": {"S": result["categories"][0]}, ":one": {"N": "1"}, ":s": {"N": str(result["score"])}, ":h": {"N": str(int(result["risk"] == "high"))}}}},
            self._counter("community_reports")])
        row = self.resource.Table(self.campaign_table).get_item(Key={"fingerprint": fp}, ConsistentRead=True)["Item"]
        return public_campaign(row)
    def campaigns(self):
        from boto3.dynamodb.conditions import Key
        table = self.resource.Table(self.campaign_table)
        rows = table.query(IndexName="RecentCampaigns", KeyConditionExpression=Key("scope").eq("COMMUNITY"),
                           ScanIndexForward=False, Limit=50).get("Items", [])
        return [public_campaign(r) for r in rows]
    def stats(self):
        table = self.resource.Table(self.stats_table)
        rows = []
        kwargs = {"ConsistentRead": True}
        while True:
            page = table.scan(**kwargs)
            rows.extend(page.get("Items", []))
            if "LastEvaluatedKey" not in page: break
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
        return stats_from({r["key"]: r["value"] for r in rows})

def make_store():
    if os.getenv("FROSTGUARD_MODE") == "aws":
        return DynamoStore(os.environ["CAMPAIGN_TABLE"], os.environ["STATS_TABLE"])
    return LocalStore(os.getenv("FROSTGUARD_DB", "frostguard.sqlite3"))
