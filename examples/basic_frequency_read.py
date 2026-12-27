"""
Example: Basic frequency read and set operations.
"""

import sys
sys.path.insert(0, '..')

from src.ic_rx7 import IcomRX7
from src.config import SERIAL_PORT, BAUD_RATE


def main():
    print("IC-RX7 Frequency Control Example")
    print("=" * 50)
    
    # Initialize connection
    rx7 = IcomRX7(port=SERIAL_PORT, baudrate=BAUD_RATE)
    
    if not rx7.connect():
        print(f"Failed to connect to {SERIAL_PORT}")
        return
    
    print(f"Connected to IC-RX7 on {SERIAL_PORT}")
    
    try:
        # Read current frequency
        print("\nReading current status...")
        status = rx7.get_status()
        print(f"  Frequency: {status['frequency']:.3f} MHz")
        print(f"  Mode: {status['mode']}")
        
        # Set new frequency (example: 145.500 MHz)
        print("\nSetting frequency to 145.500 MHz...")
        if rx7.set_frequency(145.500):
            print("  Frequency set successfully")
            
            # Verify
            freq = rx7.get_frequency()
            print(f"  Verified frequency: {freq:.3f} MHz")
        else:
            print("  Failed to set frequency")
    
    finally:
        rx7.disconnect()
        print("\nDisconnected")


if __name__ == '__main__':
    main()
