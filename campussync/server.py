"""A localhost-only HTTP server. Private feed URLs never reach the browser."""
import argparse
import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from zoneinfo import ZoneInfoNotFoundError
from .calendar import demo_events, parse_calendar

STATIC = Path(__file__).with_name("static")
MAX_FEED = 5 * 1024 * 1024
ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/styles.css": ("styles.css", "text/css")}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_feed(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Configure an HTTPS calendar feed without embedded login credentials.")
    # Only the local operator may configure this URL; never accept fetch URLs from clients.
    with build_opener(NoRedirect()).open(Request(url, headers={"User-Agent": "CampusSync/0.1"}), timeout=15) as response:
        data = response.read(MAX_FEED + 1)
    if len(data) > MAX_FEED:
        raise ValueError("Calendar exceeds the 5 MB limit.")
    return data.decode("utf-8-sig")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Avoid logging any request paths or identifying calendar data.
        pass

    def send_data(self, data, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, value, status=200):
        self.send_data(json.dumps(value).encode(), "application/json", status)

    def local_request(self):
        # Reject DNS rebinding and cross-origin browser requests.
        host = self.headers.get("Host", "")
        allowed = {"localhost", "127.0.0.1", f"localhost:{self.server.server_port}",
                   f"127.0.0.1:{self.server.server_port}"}
        origin = self.headers.get("Origin")
        return host in allowed and (not origin or origin == "http://" + host)

    def do_GET(self):
        if not self.local_request():
            return self.send_json({"error": "Local requests only."}, 403)
        path = urlsplit(self.path).path
        if path in ASSETS:
            file, mime = ASSETS[path]
            return self.send_data((STATIC / file).read_bytes(), mime)
        if path == "/api/events":
            url = os.environ.get("CANVAS_ICS_URL")
            if not url:
                return self.send_json({"events": demo_events(), "mode": "demo", "warnings": []})
            try:
                events, warnings = parse_calendar(read_feed(url), os.getenv("CAMPUS_TIMEZONE", "UTC"))
                return self.send_json({"events": events, "mode": "canvas", "warnings": warnings})
            except Exception:
                # Do not echo exceptions containing the secret calendar URL.
                return self.send_json({"error": "Unable to sync calendar. Check the private URL, timezone and connection."}, 502)
        return self.send_json({"error": "Not found."}, 404)

    def do_POST(self):
        if not self.local_request():
            return self.send_json({"error": "Local requests only."}, 403)
        if self.path != "/api/import":
            return self.send_json({"error": "Not found."}, 404)
        if self.headers.get_content_type() != "application/octet-stream":
            return self.send_json({"error": "Expected a calendar file."}, 415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = 0
        if not 0 < size <= MAX_FEED:
            return self.send_json({"error": "Choose a calendar file between 1 byte and 5 MB."}, 400)
        try:
            events, warnings = parse_calendar(self.rfile.read(size).decode("utf-8-sig"), os.getenv("CAMPUS_TIMEZONE", "UTC"))
        except (UnicodeError, ValueError, ZoneInfoNotFoundError):
            return self.send_json({"error": "Invalid calendar file or configured timezone."}, 400)
        return self.send_json({"events": events, "mode": "import", "warnings": warnings})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"CampusSync • http://127.0.0.1:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
