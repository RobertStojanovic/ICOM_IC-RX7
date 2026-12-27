"""
Example: Clone frequencies from CSV file to IC-RX7.
"""

import sys
sys.path.insert(0, '..')

from src.ic_rx7 import IcomRX7
from src.frequency_manager import FrequencyManager
from src.config import SERIAL_PORT, BAUD_RATE


def main():
    print("IC-RX7 Frequency Cloning Example")
    print("=" * 50)
    
    # Initialize frequency manager
    fm = FrequencyManager()
    
    # Load frequencies from CSV (create sample first if needed)
    csv_file = 'frequencies.csv'
    print(f"\nImporting frequencies from {csv_file}...")
    
    if not fm.import_from_csv(csv_file):
        print(f"Error: Could not read {csv_file}")
        print("Create a CSV file with format:")
        print("  Channel,Frequency,Mode,Name")
        print("  1,145.500,FM,Local Repeater")
        print("  2,146.520,FM,Simplex")
        return
    
    memories = fm.list_memories()
    print(f"Loaded {len(memories)} memory channels")
    
    # Initialize radio connection
    rx7 = IcomRX7(port=SERIAL_PORT, baudrate=BAUD_RATE)
    
    if not rx7.connect():
        print(f"Failed to connect to {SERIAL_PORT}")
        return
    
    print(f"Connected to IC-RX7 on {SERIAL_PORT}")
    
    try:
        # Clone frequencies to radio
        print("\nCloning frequencies to IC-RX7...")
        for mem in memories:
            print(f"  Setting {mem}... ", end='', flush=True)
            if rx7.set_frequency(mem.frequency):
                print("OK")
            else:
                print("FAILED")
    
    finally:
        rx7.disconnect()
        print("\nDisconnected")


if __name__ == '__main__':
    main()
