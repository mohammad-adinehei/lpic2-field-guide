"""Disposable HTTP backend. Reach it through the Compose lab's NGINX."""
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


class LabHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        payload = {"instance": os.environ.get("INSTANCE_NAME", "local"),
                   "path": path, "generated_at_ns": time.time_ns()}
        status = 200
        if path == "/slow":
            time.sleep(0.75)
        elif path == "/large":
            payload["data"] = "Example data for demonstrating gzip. " * 1500
        elif path not in {"/health", "/who"}:
            status = 404
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), LabHandler).serve_forever()
