"""Shared API handler for Lambda REST proxy and local server."""
import json
import os
import logging
import base64
from engine import analyze, fingerprint, VERSION
from store import make_store

MAX_BODY = 24000
_store = None
log = logging.getLogger(__name__)

def get_store():
    global _store
    if _store is None: _store = make_store()
    return _store

def response(status, data):
    return {"statusCode": status, "headers": {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff", "Access-Control-Allow-Origin": os.getenv("ALLOWED_ORIGIN", "http://localhost:3000"),
            "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Allow-Methods": "GET,POST,OPTIONS"},
            "body": json.dumps(data, ensure_ascii=True)}

def dispatch(method, path, body=None, store=None):
    try:
        if method == "OPTIONS": return response(200, {})
        if method == "GET" and path == "/health":
            # Check the actual storage dependency, not just Lambda process availability.
            (store or get_store()).stats()
            return response(200, {"status": "ok", "mode": os.getenv("FROSTGUARD_MODE", "local"), "storage": "dynamodb" if os.getenv("FROSTGUARD_MODE") == "aws" else "sqlite", "engine_version": VERSION})
        if method == "GET" and path in ("/stats", "/campaigns"):
            store = store or get_store()
            return response(200, store.stats() if path == "/stats" else {"campaigns": store.campaigns(), "scope": "community reports; not verified threats", "limit": 50})
        if method != "POST" or path not in ("/analyze", "/report"):
            return response(404, {"error": "Endpoint not found."})
        if not isinstance(body, (str, bytes)) or len(body.encode("utf-8") if isinstance(body, str) else body) > MAX_BODY:
            return response(413, {"error": "Request body too large or missing."})
        payload = json.loads(body)
        if not isinstance(payload, dict): raise ValueError("Expected a JSON object.")
        content = payload.get("content")
        input_type = payload.get("input_type", "auto")
        result = analyze(content, input_type)
        store = store or get_store()
        if path == "/analyze":
            store.scan(result)
            return response(200, result)
        if result["score"] < 25:
            return response(400, {"error": "Only campaigns with caution or high-risk heuristic results can be reported."})
        fp = fingerprint(content, input_type)
        campaign = store.report(fp, result)
        return response(200, {"campaign": campaign, "duplicate": campaign["report_count"] > 1})
    except (ValueError, TypeError, UnicodeError) as exc:
        # JSON parse errors can include user-supplied substrings; return a generic error.
        msg = "Invalid JSON request." if isinstance(exc, json.JSONDecodeError) else "Invalid input. Provide 1–4000 characters and a supported input type."
        return response(400, {"error": msg})
    except Exception as exc:
        # Do not log raw request data or upstream exception bodies.
        log.error("API operation failed: %s", type(exc).__name__)
        return response(503, {"error": "Service unavailable. Please retry later."})

def lambda_handler(event, context):
    body = event.get("body")
    if event.get("isBase64Encoded") and body:
        try:
            if len(body) > MAX_BODY * 2: return response(413, {"error": "Request too large."})
            body = base64.b64decode(body, validate=True)
        except (ValueError, TypeError):
            return response(400, {"error": "Invalid request encoding."})
    return dispatch(event.get("httpMethod", ""), event.get("path", ""), body)
