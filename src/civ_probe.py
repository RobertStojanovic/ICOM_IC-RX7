"""Probe whether the radio answers CI-V control commands (read-only commands only).

The clone cable is single-wire, so every byte we send echoes back; echoes are
stripped and only frames addressed to the controller (E0) count as answers.

    python -m src.civ_probe --port COM4
"""

import argparse
import time

import serial

CTRL = 0xE0


def frames(buf: bytes):
    """Split a byte stream into FE FE ... FD frames."""
    out, i = [], 0
    while True:
        s = buf.find(b"\xFE\xFE", i)
        if s < 0:
            return out
        e = buf.find(b"\xFD", s)
        if e < 0:
            return out
        f = buf[s:e + 1]
        while f.startswith(b"\xFE\xFE\xFE"):
            f = f[1:]
        out.append(f)
        i = e + 1


def ask(ser: serial.Serial, to: int, cmd: bytes, wait: float = 0.15):
    pkt = bytes([0xFE, 0xFE, to, CTRL]) + cmd + b"\xFD"
    ser.reset_input_buffer()
    ser.write(pkt)
    ser.flush()
    time.sleep(wait)
    raw = ser.read(ser.in_waiting or 1)
    answers = [f for f in frames(raw) if len(f) >= 5 and f[2] == CTRL and f != pkt]
    return pkt, raw, answers


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", default="COM4")
    ap.add_argument("--no-scan", action="store_true", help="skip the full address scan")
    a = ap.parse_args()

    found = []
    for baud in (9600, 19200, 4800, 38400):
        with serial.Serial(a.port, baud, timeout=0.1) as ser:
            time.sleep(0.2)
            for label, to, cmd in (("read ID (19 00) to broadcast 00", 0x00, b"\x19\x00"),
                                   ("read frequency (03) to broadcast 00", 0x00, b"\x03"),
                                   ("read frequency (03) to 78", 0x78, b"\x03")):
                pkt, raw, ans = ask(ser, to, cmd)
                echo = "echo seen" if pkt in raw else "no echo"
                print(f"{baud:>5}  {label:<38} {echo:<9} answers: {' | '.join(f.hex(' ') for f in ans) or '-'}")
                found += [(baud, f) for f in ans]

    if not a.no_scan:
        print("\nScanning addresses 01-DF with read frequency (03) at 9600 ...")
        with serial.Serial(a.port, 9600, timeout=0.05) as ser:
            time.sleep(0.2)
            for to in range(0x01, 0xE0):
                _, _, ans = ask(ser, to, b"\x03", 0.08)
                for f in ans:
                    print(f"  address {to:02X} answered: {f.hex(' ')}")
                    found.append((9600, f))

    print("\nResult:", "the radio answered CI-V." if found else "no CI-V answers at all.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
