# Icom IC-RX7 Cloning Tool

Tools for reading, viewing, editing and writing the memory of the Icom IC-RX7 receiver over its clone cable.

## Browser clone tool

`web/rx7-clone-tool.html` is a single-page tool that talks to the radio with Web Serial (Chrome or Edge).

- Reads the radio's full memory (clone out) and shows channels, groups, categories, Program Search and Basic Search in a CS-RX7-style view, with an LCD-style display.
- Edits channels, groups, categories, search banks and Basic Search bands, including adding, deleting and moving entries.
- Opens and saves CS-RX7 `.icf` files and raw `.rx7img` images.
- Writes back to the radio (clone in) after consistency checks and a backup prompt, then reads the radio again to verify.
- Exports and imports CSV for memory channels (whole memory, a category or a group), Program Search banks and links, and Basic Search bands. Imports are checked row by row and show a summary of what changes before anything is applied.
- Scanner control over CI-V (address 78, 9600 baud, radio in VFO mode): live frequency, mode, signal and busy display; tuning; and PC scans of a frequency range, memory channels, Program Search banks or links, or Basic Search bands, with an activity log you can save as CSV.

Run it locally, since Web Serial needs a local or secure origin:

```
start_server.cmd
```

Then open `http://127.0.0.1:8080/clone` in Chrome or Edge.

> **Caution:** writing to the radio replaces its whole memory. The write sequence has been tested against a simulated radio, and the memory layout was worked out from CS-RX7 files. Always save a backup `.icf` before writing.

`src/rx7_image.py` decodes a memory image from Python. `examples/*.icf` holds sample CS-RX7 files.

## Python CAT tools

A Python-based interface for controlling and managing frequencies on the Icom IC-RX7 receiver via Serial CAT protocol.

## Features

- Read/write frequencies from the IC-RX7
- Clone memory channels
- Frequency scanning with configurable step/dwell
- CSV memory read/write/apply commands
- Readback verification after frequency changes
- Local HTML scan dashboard with results table
- Interface with the receiver via Serial CAT protocol
- OLED display integration (optional)
- Store and manage frequency configurations

## Hardware Requirements

- PC with USB or Serial port
- Icom IC-RX7 receiver
- USB-to-Serial cable or RS-232 connection
- (Optional) OLED display connected via I2C

## Project Structure

```
icom-ic-rx7/
├── src/
│   ├── __init__.py
│   ├── main.py                 # Main application entry point
│   ├── cat_protocol.py         # Icom CAT protocol implementation
│   ├── ic_rx7.py              # IC-RX7 specific commands
│   ├── serial_interface.py     # Serial port communication
│   ├── frequency_manager.py    # Frequency/memory management
│   └── config.py              # Configuration and constants
├── examples/
│   ├── basic_frequency_read.py
│   ├── clone_frequencies.py
│   └── frequency_sweep.py
├── tests/
│   ├── __init__.py
│   └── test_cat_protocol.py
├── requirements.txt
├── .env.example
└── README.md
```

## Installation

1. Clone or create this project
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure your serial port in `.env`

## Quick Start

```python
from src.ic_rx7 import IcomRX7

# Initialize connection
rx7 = IcomRX7(port='COM3', baudrate=9600)

# Read current frequency
freq = rx7.get_frequency()
print(f"Current frequency: {freq} MHz")

# Set new frequency
rx7.set_frequency(145.500)
```

CLI example from the project root:

```bash
python -m src.main status
```

More CLI examples:

```bash
python -m src.main freq 145.500
python -m src.main scan 118.000 136.000 --step 0.025 --dwell-ms 100
python -m src.main mem write airband.csv --entry "1,118.000,AM,TWR" --entry "2,121.500,AM,Guard"
python -m src.main mem read airband.csv
python -m src.main mem apply airband.csv
```

Web UI:

```bash
python -m src.web_ui
```

Then open `http://127.0.0.1:8080` in your browser.

Raw CI-V monitor:

```bash
python -m src.main monitor --port COM4 --baud 9600 --seconds 10 --send "FE FE 78 E0 1A 00 00 01 FD"
```

This prints raw bytes from the radio and is useful for testing unsupported memory-bank commands.

## CAT Protocol

The Icom CAT protocol is used for serial communication with the receiver. See `src/cat_protocol.py` for protocol implementation details.

## Documentation

- [IC-RX7 Manual](https://www.icomjapan.com/) - Official Icom documentation
- CAT Protocol details in `src/cat_protocol.py`

## License

Copyright (C) 2026 RobertStojanovic

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See [LICENSE](LICENSE) for the full text (GPL-3.0).
