#! /usr/bin/python3
# -*- coding: utf-8 -*-
"""
Embedded web server for Gacrux.

Serves static files (HTML, CSS, JS, images, PDF, ...) from a root folder,
and runs chessserver for POST requests to /chessserver/chessserver.py,
the same URL the CGI version uses.

Usage:
    py -m gacrux.webserver [--root <folder>] [--host 127.0.0.1] [--port 6464]

The web site is distributed with the package in gacrux/www.gacrux, which is the
default root. Another folder can be given with --root or in the environment
variable GACRUX_WWW.
"""
import argparse
import http.server
import mimetypes
import os
import subprocess
import sys
from functools import partial

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 6464
DEFAULT_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "www.gacrux")
CHESSSERVER_PATHS = ("/chessserver/chessserver.py", "/chessserver")
CHESSSERVER_TIMEOUT = 300  # seconds
WRITE_CHUNK = 64 * 1024     # bytes per socket write for chessserver answers
MAX_REQUEST_SIZE = 50 * 1024 * 1024  # bytes

# Make sure the common web types are right, independent of the Windows registry
for _ext, _type in {
    ".html": "text/html",
    ".htm": "text/html",
    ".css": "text/css",
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".ico": "image/x-icon",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".trf": "text/plain",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
}.items():
    mimetypes.add_type(_type, _ext)

TEXT_TYPES = ("text/", "application/json", "text/javascript", "image/svg+xml")


class GacruxRequestHandler(http.server.SimpleHTTPRequestHandler):
    server_version = "GacruxWeb"

    def end_headers(self):
        # Let the browser keep files, but ask each time whether they changed (304 if not)
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def guess_type(self, path):
        ctype = super().guess_type(path)
        if ctype.startswith(TEXT_TYPES) and "charset" not in ctype:
            ctype += "; charset=utf-8"
        return ctype

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path not in CHESSSERVER_PATHS:
            self.send_error(404, "Not found")
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_REQUEST_SIZE:
            self.send_error(413, "Request too large")
            return
        body = self.rfile.read(length) if length > 0 else b""
        status, ctype, data = run_chessserver(body)
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        # Write in pieces: one large write (some 100 kB) to the socket sometimes
        # stalls on Windows and the client gets a truncated answer or a reset.
        for start in range(0, len(data), WRITE_CHUNK):
            self.wfile.write(data[start:start + WRITE_CHUNK])


def run_chessserver(body):
    """Run gacrux.chessserver in a subprocess, CGI style: JSON on stdin, answer on stdout."""
    package_parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["GACRUX_LOCAL"] = "1"  # running on the user's own computer: no online size limits
    env["PYTHONPATH"] = package_parent + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "gacrux.chessserver"],
            input=body,
            capture_output=True,
            env=env,
            cwd=package_parent,
            timeout=CHESSSERVER_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return 504, "application/json; charset=utf-8", b'{"status": {"code": 504, "error": ["chessserver timed out"]}}'
    out = proc.stdout
    ctype = "application/json; charset=utf-8"
    # chessserver may write CGI headers first, ended by an empty line.
    # Text mode on Windows writes "\r\n" as "\r\r\n", so strip every "\r".
    if out[:13].lower() == b"content-type:":
        pos = 0
        while True:
            end = out.find(b"\n", pos)
            if end < 0:
                break
            line = out[pos:end].strip(b"\r")
            pos = end + 1
            if not line:
                out = out[pos:]
                break
            name, _, value = line.partition(b":")
            if name.strip().lower() == b"content-type":
                ctype = value.strip().decode("latin-1")
    if not out.strip():
        if proc.stderr:
            sys.stderr.write(proc.stderr.decode("utf-8", "replace"))
        return 500, "application/json; charset=utf-8", b'{"status": {"code": 500, "error": ["chessserver gave no output"]}}'
    return 200, ctype, out


def main(argv=None):
    parser = argparse.ArgumentParser(description="Gacrux embedded web server",
                                     epilog="Manual: https://www.gacrux.no/doc/GacruxSoftware.pdf")
    parser.add_argument("--root", default=os.environ.get("GACRUX_WWW", DEFAULT_ROOT),
                        help="folder with the web site (default: $GACRUX_WWW or gacrux/www.gacrux)")
    parser.add_argument("--host", default=DEFAULT_HOST,
                        help="interface to listen on (default 127.0.0.1, use 0.0.0.0 for all)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="port (default 6464)")
    args = parser.parse_args(argv)

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        parser.error("root folder does not exist: " + root)
    handler = partial(GacruxRequestHandler, directory=root)
    httpd = http.server.ThreadingHTTPServer((args.host, args.port), handler)
    shown = "localhost" if args.host in ("127.0.0.1", "0.0.0.0") else args.host
    print("Gacrux web server: serving " + root)
    print("Open http://" + shown + ":" + str(args.port) + "/   (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
