"""Loopback-only test upstream for the NGINX field lab."""
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlsplit(self.path).path == "/slow":
            time.sleep(3)
        response = (json.dumps({
            "uri": self.path,
            "host": self.headers.get("Host"),
            "scheme": self.headers.get("X-Forwarded-Proto"),
            "forwarded_for": self.headers.get("X-Forwarded-For"),
        }) + "\n").encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        try:
            self.wfile.write(response)
        except (BrokenPipeError, ConnectionResetError):
            pass  # The proxy already timed out during the deliberate /slow test.


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 18081), Handler) as server:
        server.serve_forever()
