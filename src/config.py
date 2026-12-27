"""
Configuration and constants.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Serial connection settings
SERIAL_PORT = os.getenv('SERIAL_PORT', 'COM4')
BAUD_RATE = int(os.getenv('BAUD_RATE', '9600'))
TIMEOUT = float(os.getenv('TIMEOUT', '1.0'))

# IC-RX7 settings
RADIO_ADDRESS = int(os.getenv('RADIO_ADDRESS', '0x78'), 16)
