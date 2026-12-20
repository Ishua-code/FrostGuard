"""Dependency-free local HTTP adapter for the exact Lambda API."""
import os
import time
from collections import defaultdict, deque
from threading import Lock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from app import dispatch, response, MAX_BODY

lock = Lock()
requests = defaultdict(deque)
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_): pass
    def handle_request(self):
        client = self.client_address[0]
        with lock:
            q = requests[client]
            now = time.monotonic()
            while q and q[0] < now - 60: q.popleft()
            allowed = len(q) < 120
            if allowed: q.append(now)
        if not allowed:
            result = response(429, {"error": "Too many requests. Try again in a minute."})
        else:
            body = None
            if self.command == "POST":
                try: size = int(self.headers.get("Content-Length", "0"))
                except ValueError: size = -1
                if size < 0 or size > MAX_BODY:
                    self.close_connection = True
                    return self.send_result(response(413, {"error": "Request too large."}))
                body = self.rfile.read(size)
            result = dispatch(self.command, urlsplit(self.path).path, body)
        self.send_result(result)
    def send_result(self, result):
        self.send_response(result["statusCode"])
        for k, v in result["headers"].items(): self.send_header(k, v)
        raw = result["body"].encode()
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    do_GET = do_POST = do_OPTIONS = handle_request

if __name__ == "__main__":
    os.environ["FROSTGUARD_MODE"] = "local"
    port = int(os.getenv("PORT", "8000"))
    print(f"FrostGuard local API: http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
