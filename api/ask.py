"""Vercel adapter: serve reviewed synthetic public evidence only."""
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import handler_for
from civic import Lab

class handler(BaseHTTPRequestHandler):
    def __new__(cls, *args, **kwargs):
        lab = Lab(ROOT / 'fixtures/civic/public-manifest.json')
        try:
            return handler_for(lab)(*args, **kwargs)
        finally:
            lab.db.close()
