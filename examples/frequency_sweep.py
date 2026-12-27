"""
Example: Scan a frequency range.
"""

import sys
sys.path.insert(0, '..')

from src.ic_rx7 import IcomRX7
from src.config import SERIAL_PORT, BAUD_RATE


def main():
    print("IC-RX7 Frequency Sweep Example")
    print("=" * 50)
    
    # Initialize connection
    rx7 = IcomRX7(port=SERIAL_PORT, baudrate=BAUD_RATE)
    
    if not rx7.connect():
        print(f"Failed to connect to {SERIAL_PORT}")
        return
    
    print(f"Connected to IC-RX7 on {SERIAL_PORT}")
    
    try:
        # Sweep through a frequency range
        print("\nScanning 145.000 - 145.100 MHz in 25 kHz steps...")
        print("Frequency (MHz) | Signal Strength")
        print("-" * 32)
        
        start_freq = 145.000
        end_freq = 145.100
        step = 0.025  # 25 kHz
        
        current_freq = start_freq
        while current_freq <= end_freq:
            if rx7.set_frequency(current_freq):
                # In a real application, you would read signal strength here
                print(f"{current_freq:.3f}         | [Signal reading would go here]")
            current_freq += step
    
    finally:
        rx7.disconnect()
        print("\nDisconnected")


if __name__ == '__main__':
    main()
