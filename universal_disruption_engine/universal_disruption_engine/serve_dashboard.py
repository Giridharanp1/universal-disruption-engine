#!/usr/bin/env python3
"""Serve the separated frontend at http://localhost:3000."""

import http.server
import os
import socketserver
from pathlib import Path


PORT = 3000
FRONTEND_PATH = Path(__file__).parent / "frontend"


class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "":
            self.path = "/index.html"
        return super().do_GET()


def main():
    os.chdir(FRONTEND_PATH)

    with socketserver.TCPServer(("", PORT), DashboardHandler) as httpd:
        url = f"http://localhost:{PORT}"
        print("")
        print("Atmos Forecast Console")
        print(f"Frontend: {url}")
        print(f"Serving:  {FRONTEND_PATH}")
        print("Backend:  http://localhost:8000")
        print("")

        try:
            print("Press Ctrl+C to stop the server")
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nDashboard server stopped")


if __name__ == "__main__":
    main()

