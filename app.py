"""Local, public-fixture-only CivicLens review interface."""
import argparse
import json
import logging
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from civic import Lab
from review_cases import review_cases

ROOT = Path(__file__).resolve().parent
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "application/javascript; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8")}


def handler_for(lab):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            # Do not retain user questions or client identifiers.
            pass

        def output(self, code, kind, body):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
            self.end_headers()
            self.wfile.write(body)

        def data(self, code, payload):
            self.output(code, "application/json; charset=utf-8", json.dumps(payload).encode())

        def do_GET(self):
            if self.path in STATIC:
                filename, kind = STATIC[self.path]
                self.output(200, kind, (ROOT / "web" / filename).read_bytes())
            elif self.path == "/api/evaluation":
                report = json.loads((ROOT / "release-evaluation.json").read_text())
                self.data(200, {k: v for k, v in report.items() if k != "cases"})
            elif self.path == "/api/review":
                self.data(200, review_cases())
            elif self.path == "/health":
                self.data(200, {"status": "ok", "audience": "public"})
            else:
                self.data(404, {"error": "Not found."})

        def do_POST(self):
            if self.path != "/api/ask":
                return self.data(404, {"error": "Not found."})
            if self.headers.get_content_type() != "application/json":
                return self.data(415, {"error": "Send a JSON question."})
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 1 <= n <= 4096:
                    return self.data(413, {"error": "Question request is too large or empty."})
                payload = json.loads(self.rfile.read(n))
                if not isinstance(payload, dict) or set(payload) != {"question"}:
                    raise ValueError("Unexpected fields")
            except (UnicodeDecodeError, ValueError):
                return self.data(400, {"error": "Send only a question."})
            result = lab.ask(payload["question"], role="public")
            logging.info("decision=%s mode=%s ms=%s", result["status"], result.get("mode", "none"), result["elapsed_ms"])
            self.data(200, result)

    return Handler


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--semantic", action="store_true")
    args = p.parse_args()
    if args.semantic:
        from semantic import MiniLM
        model = MiniLM()
    else:
        model = None
    logging.basicConfig(level=logging.INFO)
    lab = Lab(model=model)
    with HTTPServer(("127.0.0.1", args.port), handler_for(lab)) as server:
        print(f"CivicLens (public fixtures), http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
