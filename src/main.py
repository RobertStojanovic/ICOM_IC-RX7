"""
Main application entry point.
"""

import sys
import argparse
import time
from typing import Tuple

if __package__:
    from .ic_rx7 import IcomRX7
    from .config import SERIAL_PORT, BAUD_RATE
    from .cat_protocol import IcomMode
    from .frequency_manager import FrequencyManager
    from .ci_v_monitor import monitor_ci_v
else:
    from src.ic_rx7 import IcomRX7
    from src.config import SERIAL_PORT, BAUD_RATE
    from src.cat_protocol import IcomMode
    from src.frequency_manager import FrequencyManager
    from src.ci_v_monitor import monitor_ci_v


def parse_memory_entry(entry: str) -> Tuple[int, float, IcomMode, str]:
    parts = entry.split(',', 3)
    if len(parts) < 3:
        raise ValueError("Memory entry must be: channel,frequency,mode[,name]")
    channel = int(parts[0].strip())
    frequency = float(parts[1].strip())
    mode = IcomMode[parts[2].strip().upper()]
    name = parts[3].strip() if len(parts) > 3 else ""
    return channel, frequency, mode, name


def set_frequency_with_verify(rx7: IcomRX7, frequency_mhz: float, verify: bool) -> bool:
    if not rx7.set_frequency(frequency_mhz):
        print("Failed to set frequency")
        return False
    if not verify:
        print(f"Frequency set to {frequency_mhz:.3f} MHz")
        return True

    actual = rx7.get_frequency()
    tolerance_mhz = 0.0005  # 500 Hz
    if abs(actual - frequency_mhz) <= tolerance_mhz:
        print(f"Frequency set and verified: requested {frequency_mhz:.3f} MHz, actual {actual:.3f} MHz")
        return True

    print(f"Frequency verification failed: requested {frequency_mhz:.3f} MHz, actual {actual:.3f} MHz")
    return False


def main():
    parser = argparse.ArgumentParser(description='Icom IC-RX7 Control Tool')
    parser.add_argument('--port', default=SERIAL_PORT, help=f'Serial port (default: {SERIAL_PORT})')
    parser.add_argument('--baud', type=int, default=BAUD_RATE, help=f'Baud rate (default: {BAUD_RATE})')
    parser.add_argument('--timeout', type=float, default=1.0, help='Serial read timeout in seconds (default: 1.0)')
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Status command
    status_parser = subparsers.add_parser('status', help='Show receiver status')
    status_parser.add_argument('--port', default=SERIAL_PORT, help=f'Serial port (default: {SERIAL_PORT})')
    status_parser.add_argument('--baud', type=int, default=BAUD_RATE, help=f'Baud rate (default: {BAUD_RATE})')
    status_parser.add_argument('--timeout', type=float, default=1.0, help='Serial read timeout in seconds (default: 1.0)')
    
    # Frequency command
    freq_parser = subparsers.add_parser('freq', help='Read/set frequency')
    freq_parser.add_argument('frequency', nargs='?', type=float, help='Frequency in MHz (omit to read)')
    freq_parser.add_argument('--port', default=SERIAL_PORT, help=f'Serial port (default: {SERIAL_PORT})')
    freq_parser.add_argument('--baud', type=int, default=BAUD_RATE, help=f'Baud rate (default: {BAUD_RATE})')
    freq_parser.add_argument('--no-verify', action='store_true', help='Skip readback verification after setting frequency')
    
    # Mode command
    mode_parser = subparsers.add_parser('mode', help='Read/set mode')
    mode_parser.add_argument('mode', nargs='?', help='Mode (LSB, USB, AM, CW, RTTY, FM)')
    mode_parser.add_argument('--port', default=SERIAL_PORT, help=f'Serial port (default: {SERIAL_PORT})')
    mode_parser.add_argument('--baud', type=int, default=BAUD_RATE, help=f'Baud rate (default: {BAUD_RATE})')

    # Scan command
    scan_parser = subparsers.add_parser('scan', help='Scan a frequency range')
    scan_parser.add_argument('start', type=float, help='Start frequency in MHz')
    scan_parser.add_argument('end', type=float, help='End frequency in MHz')
    scan_parser.add_argument('--step', type=float, default=0.025, help='Step in MHz (default: 0.025)')
    scan_parser.add_argument('--dwell-ms', type=int, default=150, help='Pause after each step in ms (default: 150)')
    scan_parser.add_argument('--port', default=SERIAL_PORT, help=f'Serial port (default: {SERIAL_PORT})')
    scan_parser.add_argument('--baud', type=int, default=BAUD_RATE, help=f'Baud rate (default: {BAUD_RATE})')

    # Raw CI-V monitor
    monitor_parser = subparsers.add_parser('monitor', help='Monitor raw CI-V traffic on the serial port')
    monitor_parser.add_argument('--port', default=SERIAL_PORT, help=f'Serial port (default: {SERIAL_PORT})')
    monitor_parser.add_argument('--baud', type=int, default=BAUD_RATE, help=f'Baud rate (default: {BAUD_RATE})')
    monitor_parser.add_argument('--timeout', type=float, default=1.0, help='Serial read timeout in seconds (default: 1.0)')
    monitor_parser.add_argument('--seconds', type=float, default=15.0, help='How long to listen before exiting (default: 15.0)')
    monitor_parser.add_argument('--send', default=None, help='Hex command to send before listening, e.g. FE FE 78 E0 03 FD')
    monitor_parser.add_argument('--send-delay', type=float, default=0.25, help='Pause after sending the command, in seconds')

    # Memory CSV commands
    mem_parser = subparsers.add_parser('mem', help='Memory CSV read/write/apply commands')
    mem_parser.add_argument('--port', default=SERIAL_PORT, help=f'Serial port (default: {SERIAL_PORT})')
    mem_parser.add_argument('--baud', type=int, default=BAUD_RATE, help=f'Baud rate (default: {BAUD_RATE})')
    mem_subparsers = mem_parser.add_subparsers(dest='mem_command', help='Memory command')

    mem_read_parser = mem_subparsers.add_parser('read', help='Read and display memories from CSV')
    mem_read_parser.add_argument('file', help='CSV file path')

    mem_write_parser = mem_subparsers.add_parser('write', help='Write memories to CSV')
    mem_write_parser.add_argument('file', help='CSV file path')
    mem_write_parser.add_argument(
        '--entry',
        action='append',
        required=True,
        help='Memory entry in format: channel,frequency,mode[,name] (repeat --entry for multiple)'
    )

    mem_apply_parser = mem_subparsers.add_parser('apply', help='Apply memories from CSV to radio (frequency + mode)')
    mem_apply_parser.add_argument('file', help='CSV file path')
    mem_apply_parser.add_argument('--no-verify', action='store_true', help='Skip readback verification')
    
    args = parser.parse_args()

    if args.command == 'monitor':
        try:
            monitor_ci_v(
                port=args.port,
                baudrate=args.baud,
                timeout=args.timeout,
                listen_seconds=args.seconds,
                send_hex=args.send,
                send_delay_seconds=args.send_delay,
            )
            return 0
        except ValueError as exc:
            print(f"Invalid monitor parameters: {exc}")
            return 1

    if args.command == 'mem':
        manager = FrequencyManager()
        if args.mem_command == 'read':
            if not manager.import_from_csv(args.file):
                return 1
            for memory in manager.list_memories():
                print(memory)
            return 0

        if args.mem_command == 'write':
            try:
                for entry in args.entry:
                    channel, frequency, mode, name = parse_memory_entry(entry)
                    manager.add_memory(channel, frequency, mode, name)
            except (KeyError, ValueError) as error:
                print(f"Invalid --entry value: {error}")
                return 1
            manager.export_to_csv(args.file)
            print(f"Wrote {len(manager.list_memories())} memories to {args.file}")
            return 0

        if args.mem_command == 'apply':
            if not manager.import_from_csv(args.file):
                return 1
            memories = manager.list_memories()
            if not memories:
                print("No memories found in CSV")
                return 1

            rx7 = IcomRX7(port=args.port, baudrate=args.baud)
            if not rx7.connect():
                print(f"Error: Failed to connect to {args.port}")
                return 1

            try:
                failures = 0
                for memory in memories:
                    if not set_frequency_with_verify(rx7, memory.frequency, verify=not args.no_verify):
                        failures += 1
                        continue
                    if not rx7.set_mode(memory.mode):
                        print(f"Failed to set mode for CH{memory.channel:03d}")
                        failures += 1
                if failures:
                    print(f"Apply completed with {failures} failure(s)")
                    return 1
                print(f"Applied {len(memories)} memories successfully")
                return 0
            finally:
                rx7.disconnect()

        mem_parser.print_help()
        return 1

    if args.command not in ('status', 'freq', 'mode', 'scan', 'monitor'):
        parser.print_help()
        return 1

    rx7 = IcomRX7(port=args.port, baudrate=args.baud)
    if not rx7.connect():
        print(f"Error: Failed to connect to {args.port}")
        return 1

    try:
        if args.command == 'status':
            status = rx7.get_status()
            print(f"Frequency: {status['frequency']:.3f} MHz")
            print(f"Mode: {status['mode']}")
            return 0

        if args.command == 'freq':
            if args.frequency is not None:
                return 0 if set_frequency_with_verify(rx7, args.frequency, verify=not args.no_verify) else 1
            freq = rx7.get_frequency()
            print(f"Frequency: {freq:.3f} MHz")
            return 0

        if args.command == 'mode':
            if args.mode:
                try:
                    mode_value = IcomMode[args.mode.upper()]
                except KeyError:
                    print("Invalid mode. Use one of: LSB, USB, AM, CW, RTTY, FM, WFM")
                    return 1
                if rx7.set_mode(mode_value):
                    print(f"Mode set to {mode_value.name}")
                    return 0
                print("Failed to set mode")
                return 1

            mode = rx7.get_mode()
            print(f"Mode: {mode}")
            return 0

        if args.command == 'scan':
            if args.step <= 0:
                print("Step must be greater than 0")
                return 1
            direction = 1 if args.end >= args.start else -1
            step = abs(args.step) * direction
            current = args.start
            points_scanned = 0
            print("Target (MHz) | Actual (MHz) | Mode")
            print("----------------------------------")
            while (direction > 0 and current <= args.end + 1e-9) or (direction < 0 and current >= args.end - 1e-9):
                if set_frequency_with_verify(rx7, current, verify=True):
                    actual = rx7.get_frequency()
                    mode = rx7.get_mode()
                    print(f"{current:11.3f} | {actual:11.3f} | {mode}")
                else:
                    print(f"{current:11.3f} | FAILED")
                points_scanned += 1
                if args.dwell_ms > 0:
                    time.sleep(args.dwell_ms / 1000.0)
                current = round(current + step, 6)
            print(f"Scan complete: {points_scanned} point(s)")
            return 0
    finally:
        rx7.disconnect()

    return 0


if __name__ == '__main__':
    sys.exit(main())
