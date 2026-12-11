"""Serve the recorded offline evaluation, not a live hosted benchmark."""
import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        report = json.loads((Path(__file__).resolve().parents[1] / 'release-evaluation.json').read_text())
        data = json.dumps({k: v for k, v in report.items() if k != 'cases'}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)
