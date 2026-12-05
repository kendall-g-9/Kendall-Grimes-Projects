"""Opens Investing Lab in its own window - no browser, no Terminal.

Starts the Streamlit server in the background on a free port, shows it in a native macOS window,
and shuts the server down when the window closes. Logs go to launcher.log next to this file.
"""
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import webview

APP_DIR = Path(__file__).resolve().parent
LOG = APP_DIR / "launcher.log"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_until_up(url: str, proc: subprocess.Popen, timeout: float = 90) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url + "/_stcore/health", timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.4)
    return False


LOADING = """<html><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;
background:#FAF8F3;font-family:-apple-system,sans-serif;color:#1F2A24;border-top:4px solid #2E7D4F">
<div style="text-align:center"><div style="font-size:42px">📈</div><h2 style="color:#2E7D4F">Investing Lab</h2>
<p style="color:#5B7083">Loading market data…</p></div></body></html>"""

ERROR = """<html><body style="font-family:-apple-system,sans-serif;padding:40px;background:#FAF8F3">
<h2 style="color:#d1453b">Investing Lab couldn't start</h2><p>Details are in:</p><code>{log}</code></body></html>"""


def main():
    os.chdir(APP_DIR)
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    log = open(LOG, "w")
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true",
         "--server.port", str(port), "--server.address", "127.0.0.1"],
        cwd=APP_DIR, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)

    window = webview.create_window("Investing Lab", html=LOADING, width=1440, height=920, min_size=(900, 600))

    def load():
        if wait_until_up(url, proc):
            window.load_url(url)
        else:
            window.load_html(ERROR.format(log=LOG))

    def shutdown():
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)

    try:
        webview.start(load)
    finally:
        shutdown()


if __name__ == "__main__":
    main()
