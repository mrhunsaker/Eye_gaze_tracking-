# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Static file server for the Eye Gaze Study app.

Run with uv (creates an isolated environment automatically):

    uv run serve.py            # http://127.0.0.1:8000
    uv run serve.py 8500       # custom port
    uv run serve.py --open     # also open the browser

Or without uv: python3 serve.py
"""

import http.server
import sys
import webbrowser
from pathlib import Path

PORT = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8000
ROOT = Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self):
        super().__init__(directory=str(ROOT))

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}/index.html"
    print(f"Eye Gaze Study serving at {url}  (Ctrl+C to stop)")
    if "--open" in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
