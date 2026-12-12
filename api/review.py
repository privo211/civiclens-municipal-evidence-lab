"""Serve only the fixed, fictional source-review scenarios."""
import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from review_cases import review_cases

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        data = json.dumps(review_cases()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
