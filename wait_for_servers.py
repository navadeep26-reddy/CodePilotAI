"""Wait for the local development servers before opening the browser."""
import time
import urllib.request

deadline = time.monotonic() + 90
for url in ("http://127.0.0.1:8000/api/health", "http://localhost:5173/"):
    while True:
        try:
            with urllib.request.urlopen(url, timeout=2):
                break
        except OSError:
            if time.monotonic() >= deadline:
                print(f"Server did not become ready: {url}")
                raise SystemExit(1)
            time.sleep(1)
