#!/usr/bin/env python3
"""Website dumper: satu halaman (input / upload / Execute / unduh .lua atau .txt).

Hanya memakai pustaka standar Python, jadi jalan di Wispbyte (Python saja) maupun di sandbox.
Mesin dump-nya sama dengan bot Discord: scripts/dump_cli.py.

Pakai:
    python3 webapp.py                 # situs di PORT (default 8080)
    KENV1_WITH_BOT=1 python3 webapp.py  # situs + bot Discord sekaligus (satu port)
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(ROOT, "web")
DUMP_CLI = os.path.join(ROOT, "scripts", "dump_cli.py")
PORT = int(os.environ.get("PORT", "8080"))
MAX_BYTES = 10 * 1024 * 1024
EXEC_TIMEOUT = 300
PYTHON = sys.executable
_bot_proc: subprocess.Popen | None = None


def _python_for_engine() -> str:
    """Pakai venv kalau ada (sandbox), kalau tidak pakai python sekarang (Wispbyte)."""
    venv = os.path.join(ROOT, ".venv", "bin", "python")
    return venv if os.access(venv, os.X_OK) else PYTHON


class Handler(BaseHTTPRequestHandler):
    server_version = "kenv1-web/1.0"

    def log_message(self, fmt: str, *args) -> None:  # ringkas: jangan banjiri konsol
        if "/api/execute" in getattr(self, "requestline", ""):
            sys.stdout.write("[web] %s\n" % (self.requestline,))
            sys.stdout.flush()

    def _send(self, status: int, ctype: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(body)
        except BrokenPipeError:
            pass

    def _json(self, status: int, payload: dict) -> None:
        self._send(status, "application/json; charset=utf-8", json.dumps(payload).encode("utf-8"))

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        if path in {"/", "/index.html", "/app"}:
            index = os.path.join(WEB_DIR, "index.html")
            try:
                with open(index, "rb") as fh:
                    self._send(200, "text/html; charset=utf-8", fh.read())
            except OSError:
                self._send(500, "text/plain; charset=utf-8", b"web/index.html tidak ditemukan")
            return
        if path in {"/healthz", "/ping", "/health"}:
            self._send(200, "text/plain; charset=utf-8", b"OK")
            return
        if path == "/json":
            self._json(200, {"status": "ok", "port": PORT, "time": int(time.time())})
            return
        self._send(404, "text/plain; charset=utf-8", b"Not Found")

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        if path != "/api/execute":
            self._send(404, "text/plain; charset=utf-8", b"Not Found")
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            self._json(400, {"ok": False, "error": "Body kosong."})
            return
        if length > MAX_BYTES:
            self._json(413, {"ok": False, "error": "Input lebih dari 10 MB."})
            return
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8", errors="replace"))
        except ValueError:
            self._json(400, {"ok": False, "error": "JSON tidak valid."})
            return
        code = str(payload.get("code") or "")
        if not code.strip():
            self._json(400, {"ok": False, "error": "Kode kosong."})
            return

        started = time.monotonic()
        try:
            proc = subprocess.run(
                [_python_for_engine(), DUMP_CLI],
                input=code.encode("utf-8", errors="replace"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=EXEC_TIMEOUT,
                cwd=ROOT,
            )
        except subprocess.TimeoutExpired:
            self._json(200, {"ok": False, "error": f"Timeout setelah {EXEC_TIMEOUT}s."})
            return
        except Exception as exc:
            self._json(500, {"ok": False, "error": f"gagal menjalankan mesin: {type(exc).__name__}: {exc}"})
            return

        out = proc.stdout.decode("utf-8", errors="replace").strip().splitlines()
        line = ""
        for candidate in reversed(out):
            if candidate.startswith("{"):
                line = candidate
                break
        if not line:
            err = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
            detail = err[-1] if err else "mesin tidak mengembalikan apa pun"
            self._json(200, {"ok": False, "error": detail, "elapsed_ms": int((time.monotonic() - started) * 1000)})
            return
        try:
            result = json.loads(line)
        except ValueError:
            self._json(200, {"ok": False, "error": "keluaran mesin tidak bisa dibaca"})
            return
        result.setdefault("elapsed_ms", int((time.monotonic() - started) * 1000))
        self._json(200, result)


def _start_bot_if_asked() -> None:
    global _bot_proc
    if os.environ.get("KENV1_WITH_BOT") != "1":
        return
    main_py = os.path.join(ROOT, "main.py")
    if not os.path.isfile(main_py):
        return
    print("[web] menjalankan bot Discord juga (main.py)…", flush=True)
    env = dict(os.environ)
    env["PORT"] = os.environ.get("BOT_PORT", "3000")
    _bot_proc = subprocess.Popen([PYTHON, "-u", main_py], cwd=ROOT, env=env)


def _shutdown(*_args) -> None:
    if _bot_proc and _bot_proc.poll() is None:
        _bot_proc.terminate()
    sys.exit(0)


def main() -> None:
    os.chdir(ROOT)
    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)
    _start_bot_if_asked()
    httpd = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    httpd.daemon_threads = True
    print(f"[web] dumper siap di http://0.0.0.0:{PORT}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
