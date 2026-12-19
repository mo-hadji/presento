"""Waraq — a small local web app: topic in, presentation out.

Run it with:   python3 app.py            (then open http://127.0.0.1:8777)
Stdlib only on purpose: no framework to install before the first demo.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import posixpath
import tempfile
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote, urlparse

from waraq import ai, engine, themes
from waraq.export_pdf import build_pdf_from_deck
from waraq.export_pptx import build_pptx

ROOT = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(ROOT, "static")
ART = os.path.join(ROOT, "waraq", "assets", "png")
MAX_BODY = 4 * 1024 * 1024

# LibreOffice peaks around 220 MB per conversion; on a 512 MB host two at once
# would run out of memory, so PDF exports are serialized.
PDF_LOCK = threading.Lock()

MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".woff2": "font/woff2",
    ".ico": "image/x-icon",
    ".json": "application/json; charset=utf-8",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "Waraq/0.2"

    # -- helpers ------------------------------------------------------------
    def _json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _error(self, message, status=400):
        self._json({"ok": False, "error": message}, status)

    def _file(self, path, download_name=None):
        with open(path, "rb") as fh:
            body = fh.read()
        ext = os.path.splitext(path)[1].lower()
        self.send_response(200)
        self.send_header("Content-Type", MIME.get(ext, mimetypes.guess_type(path)[0] or "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        if download_name:
            self.send_header(
                "Content-Disposition",
                "attachment; filename=\"%s\"; filename*=UTF-8''%s"
                % (download_name.encode("ascii", "ignore").decode() or "deck", quote(download_name)),
            )
        else:
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            raise ValueError("empty request body")
        if length > MAX_BODY:
            raise ValueError("request body too large")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def log_message(self, fmt, *args):
        print("  %s - %s" % (self.address_string(), fmt % args))

    # -- routes -------------------------------------------------------------
    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path in ("/", "/index.html"):
            return self._file(os.path.join(STATIC, "index.html"))
        if path == "/api/health":
            return self._json({
                "ok": True,
                "themes": list(themes.THEMES),
                "ai": ai.available(),
                "ai_error": None if ai.available() else ai.LAST_ERROR,
            })
        if path == "/api/themes":
            # the browser draws the preview from the same palette the exporter
            # uses, so the two can never drift apart
            return self._json({
                "ok": True,
                "themes": themes.THEMES,
                "default": themes.DEFAULT_THEME,
                "brand": {"name": themes.BRAND, "ar": themes.BRAND_AR,
                          "owner": themes.OWNER, "copyright": themes.COPYRIGHT,
                          "tagline": themes.TAGLINE},
            })
        if path.startswith("/art/"):
            # deck art: one PNG per illustration and icon, served straight out
            # of the package so the preview and the exporter share a file
            name = posixpath.basename(path[len("/art/"):])
            target = os.path.join(ART, name)
            if os.path.isfile(target) and name.endswith(".png"):
                return self._file(target)
            return self._error("not found", 404)
        if path.startswith("/static/"):
            rel = posixpath.normpath(path[len("/static/"):]).lstrip("/")
            target = os.path.join(STATIC, rel)
            if os.path.isfile(target) and target.startswith(STATIC):
                return self._file(target)
            return self._error("not found", 404)
        return self._error("not found", 404)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            payload = self._read_json()
        except Exception as exc:
            return self._error("bad request: %s" % exc, 400)

        if path == "/api/generate":
            try:
                deck = engine.build_deck(
                    payload.get("topic", ""),
                    lang=payload.get("lang", "auto"),
                    theme=payload.get("theme", themes.DEFAULT_THEME),
                    length=payload.get("length", "standard"),
                    use_model=bool(payload.get("ai", True)),
                    brief=payload.get("brief") or "",
                )
            except ValueError as exc:
                return self._error(str(exc), 422)
            return self._json({"ok": True, "deck": deck})

        if path == "/api/export":
            deck = payload.get("deck") or {}
            fmt = (payload.get("format") or "pptx").lower()
            if fmt not in {"pptx", "pdf"}:
                return self._error("format must be pptx or pdf", 422)
            try:
                name = "waraq-" + engine.slug(deck.get("title", "presentation")) + "." + fmt
                work = tempfile.mkdtemp(prefix="waraq-out-")
                out = os.path.join(work, name)
                if fmt == "pptx":
                    build_pptx(deck, out)
                else:
                    with PDF_LOCK:
                        build_pdf_from_deck(deck, out)
                return self._file(out, download_name=name)
            except Exception as exc:
                traceback.print_exc()
                return self._error("export failed: %s" % exc, 500)

        return self._error("not found", 404)


def main():
    ap = argparse.ArgumentParser(description="Waraq local server")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8777)))
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print("Waraq running at http://%s:%d" % (args.host, args.port))
    print("Gemini: %s" % ("on (%s)" % ai.PRIMARY_MODEL if ai.available() else "off - using templates"))
    print("Ctrl+C to stop.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
