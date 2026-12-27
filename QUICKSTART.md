# Icom IC-RX7 Project - Quick Start Guide

## 📋 Project Created Successfully!

For the browser-based clone tool (read, edit and write the radio's memory), see the README.

## 🚀 Getting Started

### 1. Set Up Environment
```bash
cd icom-ic-rx7
pip install -r requirements.txt
```

### 2. Configure Serial Connection
- Copy `.env.example` to `.env`
- Update with your serial port details:
  ```
  SERIAL_PORT=COM3  # Change to your port (COM3, COM4, etc.)
  BAUD_RATE=9600
  TIMEOUT=1
  RADIO_ADDRESS=0x78  # Default for IC-RX7
  ```

### 3. Test Connection
```bash
python -m src.main status
```

## 📁 Project Structure

| File | Purpose |
|------|---------|
| `src/cat_protocol.py` | Icom CAT protocol implementation |
| `src/ic_rx7.py` | IC-RX7 specific commands (frequency, mode) |
| `src/serial_interface.py` | Serial port communication |
| `src/frequency_manager.py` | Memory/frequency management |
| `src/config.py` | Configuration loading |
| `src/main.py` | Command-line interface |
| `examples/` | Usage examples |
| `tests/` | Unit tests |

## 💡 Example Usage

### Read Frequency
```python
from src.ic_rx7 import IcomRX7

rx7 = IcomRX7(port='COM3')
rx7.connect()
freq = rx7.get_frequency()
print(f"Frequency: {freq:.3f} MHz")
rx7.disconnect()
```

### Set Frequency
```python
rx7.set_frequency(145.500)  # Set to 145.500 MHz
```

### Manage Memories
```python
from src.frequency_manager import FrequencyManager
from src.cat_protocol import IcomMode

fm = FrequencyManager()
fm.add_memory(1, 145.500, IcomMode.FM, "Local Repeater")
fm.export_to_csv('frequencies.csv')
```

## 🔧 Command-Line Interface

```bash
# Show receiver status
python -m src.main status

# Read current frequency
python -m src.main freq

# Set frequency (with readback verification)
python -m src.main freq 145.500

# Read mode
python -m src.main mode

# Set mode
python -m src.main mode FM

# Scan range
python -m src.main scan 118.000 136.000 --step 0.025 --dwell-ms 100

# Memory CSV write/read/apply
python -m src.main mem write airband.csv --entry "1,118.000,AM,TWR" --entry "2,121.500,AM,Guard"
python -m src.main mem read airband.csv
python -m src.main mem apply airband.csv

# Start local HTML scanner UI
python -m src.web_ui

# Monitor raw CI-V traffic
python -m src.main monitor --port COM4 --baud 9600 --seconds 10 --send "FE FE 78 E0 1A 00 00 01 FD"
```

Open `http://127.0.0.1:8080` to run scans and load results into a table.

The monitor is useful for checking rejected memory commands and captureing raw CI-V traffic to reverse-engineer unsupported bank reads.

## 🧪 Run Tests
```bash
python -m pytest tests/
```

## 🎯 Next Steps

1. **Connect your IC-RX7** to your PC via USB or RS-232
2. **Identify the serial port** (Device Manager on Windows)
3. **Update `.env`** with correct port settings
4. **Run examples** to verify connection
5. **Extend functionality** for your specific needs

## 📚 CAT Protocol Resources

The Icom CAT protocol documentation is embedded in:
- `src/cat_protocol.py` - Protocol details and commands
- `src/ic_rx7.py` - IC-RX7 specific implementation

### Common CAT Commands
- `0x03` - Read frequency
- `0x05` - Set frequency
- `0x04` - Read mode
- `0x06` - Set mode
- `0x18` - Power on/off
- `0x1C` - PTT on/off

## ⚠️ Important Notes

- **Baud Rate**: IC-RX7 typically uses 9600 bps
- **Data Format**: 8 bits, no parity, 1 stop bit
- **Address**: Default 0x78, check your radio's settings
- **Command Timeout**: Commands expect response within ~100ms

## 🐛 Troubleshooting

**Connection fails?**
- Verify serial port is correct
- Check USB cable and drivers
- Ensure radio is powered on

**Commands don't work?**
- Check baud rate matches radio settings
- Verify radio address (0x78 default)
- Test with `pyserial` directly to isolate issues

**No response?**
- Add debug output to `serial_interface.py`
- Use a serial monitor (PuTTY, etc.) to verify connection
- Check radio firmware version

---

Happy coding! 🎉
