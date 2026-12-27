"""Raw CI-V monitor for discovering memory-bank commands."""

import argparse
import datetime
import time
from typing import Optional

import serial


def parse_hex_packet(value: str) -> bytes:
    cleaned = value.replace("0x", "").replace(" ", "").replace(",", "")
    if len(cleaned) % 2 != 0:
        raise ValueError("Hex payload must contain an even number of digits")
    try:
        return bytes.fromhex(cleaned)
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"Invalid hex payload: {value!r}") from exc


def format_packet(data: bytes) -> str:
    hex_text = " ".join(f"{byte:02X}" for byte in data)
    ascii_text = "".join(chr(byte) if 32 <= byte < 127 else "." for byte in data)
    return f"{hex_text:<40} {ascii_text}"


def monitor_ci_v(
    port: str,
    baudrate: int,
    timeout: float,
    listen_seconds: float,
    send_hex: Optional[str] = None,
    send_delay_seconds: float = 0.25,
) -> None:
    """Open a serial port and dump raw bytes echoed/received from the radio."""
    with serial.Serial(port, baudrate, timeout=timeout) as ser:
        if send_hex:
            payload = parse_hex_packet(send_hex)
            ser.write(payload)
            print(f"Sent: {payload.hex(' ')}")
            time.sleep(send_delay_seconds)

        print(f"Listening on {port} @ {baudrate} bps for {listen_seconds:.1f} seconds...")
        start_time = time.monotonic()

        while time.monotonic() - start_time < listen_seconds:
            chunk = ser.read(256)
            if not chunk:
                continue
            timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] {format_packet(chunk)}")

        print("Monitoring complete.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Raw CI-V monitor for Icom radios")
    parser.add_argument("--port", default="COM4", help="Serial port, e.g. COM4 or /dev/ttyUSB0")
    parser.add_argument("--baudrate", type=int, default=9600, help="Serial baud rate (default: 9600)")
    parser.add_argument("--timeout", type=float, default=1.0, help="Read timeout in seconds (default: 1.0)")
    parser.add_argument("--seconds", type=float, default=15.0, help="How long to listen before exiting")
    parser.add_argument("--send", default=None, help="Hex command bytes to send, e.g. FE FE 78 E0 03 FD")
    parser.add_argument("--send-delay", type=float, default=0.25, help="Delay after sending a command, in seconds")
    args = parser.parse_args()

    try:
        monitor_ci_v(
            port=args.port,
            baudrate=args.baudrate,
            timeout=args.timeout,
            listen_seconds=args.seconds,
            send_hex=args.send,
            send_delay_seconds=args.send_delay,
        )
    except serial.SerialException as exc:
        print(f"Serial error on {args.port}: {exc}")
        return 1
    except ValueError as exc:
        print(f"Value error: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
