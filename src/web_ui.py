"""
Simple local web UI for IC-RX7 scanning.
"""

import argparse
import json
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List

from csv import DictReader

if __package__:
    from .config import BAUD_RATE, SERIAL_PORT
    from .ic_rx7 import IcomRX7
else:
    from src.config import BAUD_RATE, SERIAL_PORT
    from src.ic_rx7 import IcomRX7


WEB_ROOT = Path(__file__).resolve().parent.parent / "web"
INDEX_FILE = WEB_ROOT / "index.html"
CLONE_FILE = WEB_ROOT / "rx7-clone-tool.html"
MEMORY_CSV = Path(__file__).resolve().parent.parent / "memory.csv"


def read_memory_csv() -> List[Dict[str, Any]]:
    if not MEMORY_CSV.exists():
        return []
    with MEMORY_CSV.open("r", encoding="utf-8", newline="") as handle:
        reader = DictReader(handle)
        rows = []
        for row in reader:
            rows.append({
                "channel": int(row.get("Channel", 0)),
                "frequency": float(row.get("Frequency", 0.0)),
                "mode": row.get("Mode", ""),
                "name": row.get("Name", "")
            })
    return rows


def scan_frequencies(
    port: str,
    baud: int,
    start: float,
    end: float,
    step: float,
    dwell_ms: int,
) -> List[Dict[str, Any]]:
    if step <= 0:
        raise ValueError("step must be greater than 0")

    rx7 = IcomRX7(port=port, baudrate=baud)
    if not rx7.connect():
        raise RuntimeError(f"Failed to connect to {port}")

    direction = 1 if end >= start else -1
    actual_step = abs(step) * direction
    current = start
    results: List[Dict[str, Any]] = []

    try:
        while (direction > 0 and current <= end + 1e-9) or (direction < 0 and current >= end - 1e-9):
            target = round(current, 6)
            set_ok = rx7.set_frequency(target)
            actual = rx7.get_frequency() if set_ok else 0.0
            mode = rx7.get_mode() if set_ok else "Unknown"
            results.append(
                {
                    "target_mhz": round(target, 3),
                    "actual_mhz": round(actual, 3),
                    "mode": mode,
                    "success": set_ok,
                }
            )
            if dwell_ms > 0:
                time.sleep(dwell_ms / 1000.0)
            current = round(current + actual_step, 6)
    finally:
        rx7.disconnect()

    return results


class ScanHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_index(self) -> None:
        if not INDEX_FILE.exists():
            self.send_error(HTTPStatus.NOT_FOUND, "web/index.html not found")
            return
        content = INDEX_FILE.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def _send_html(self, path: Path) -> None:
        if not path.exists():
            self.send_error(HTTPStatus.NOT_FOUND, f"{path.name} not found")
            return
        content = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        # The tool changes often: always fetch the current file, never a cached copy.
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send_index()
            return
        if self.path in ("/clone", "/rx7-clone-tool.html"):
            # Web Serial clone tool; localhost is a secure context so the port picker works here.
            self._send_html(CLONE_FILE)
            return
        if self.path == "/api/health":
            self._send_json({"ok": True})
            return
        if self.path == "/api/memory":
            self._send_json({"ok": True, "rows": read_memory_csv()})
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:
        if self.path != "/api/scan":
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")
            return

        length_header = self.headers.get("Content-Length")
        if not length_header:
            self._send_json({"ok": False, "error": "Missing Content-Length"}, HTTPStatus.BAD_REQUEST)
            return

        try:
            length = int(length_header)
        except ValueError:
            self._send_json({"ok": False, "error": "Invalid Content-Length"}, HTTPStatus.BAD_REQUEST)
            return

        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json({"ok": False, "error": "Invalid JSON body"}, HTTPStatus.BAD_REQUEST)
            return

        try:
            port = str(payload.get("port", SERIAL_PORT))
            baud = int(payload.get("baud", BAUD_RATE))
            start = float(payload["start"])
            end = float(payload["end"])
            step = float(payload.get("step", 0.025))
            dwell_ms = int(payload.get("dwell_ms", 150))
        except (KeyError, ValueError, TypeError):
            self._send_json({"ok": False, "error": "Invalid scan parameters"}, HTTPStatus.BAD_REQUEST)
            return

        try:
            rows = scan_frequencies(port=port, baud=baud, start=start, end=end, step=step, dwell_ms=dwell_ms)
        except ValueError as error:
            self._send_json({"ok": False, "error": str(error)}, HTTPStatus.BAD_REQUEST)
            return
        except RuntimeError as error:
            self._send_json({"ok": False, "error": str(error)}, HTTPStatus.BAD_REQUEST)
            return

        self._send_json({"ok": True, "rows": rows})


def main() -> int:
    parser = argparse.ArgumentParser(description="IC-RX7 web scanner UI")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--http-port", type=int, default=8080, help="HTTP port (default: 8080)")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.http_port), ScanHandler)
    print(f"Web UI running at http://{args.host}:{args.http_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping web UI...")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
