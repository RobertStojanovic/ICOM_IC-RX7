"""
Icom IC-RX7 specific command interface.
"""

from .serial_interface import SerialInterface
from .cat_protocol import CATProtocol, CATCommand, IcomMode


class IcomRX7:
    """Interface to Icom IC-RX7 receiver"""
    
    def __init__(self, port: str, baudrate: int = 9600, radio_address: int = 0x78):
        """
        Initialize IC-RX7 interface.
        
        Args:
            port: Serial port name
            baudrate: Communication speed (default 9600)
            radio_address: Icom address of the radio (default 0x78)
        """
        self.serial = SerialInterface(port, baudrate)
        self.cat = CATProtocol(radio_address)
    
    def connect(self) -> bool:
        """Connect to the receiver."""
        return self.serial.connect()
    
    def disconnect(self) -> None:
        """Disconnect from the receiver."""
        self.serial.disconnect()
    
    def is_connected(self) -> bool:
        """Check if connected to receiver."""
        return self.serial.is_connected()
    
    def get_frequency(self) -> float:
        """
        Get current receiver frequency.
        
        Returns:
            Frequency in MHz, or 0.0 if error
        """
        if not self.is_connected():
            print("Not connected to receiver")
            return 0.0
        
        cmd = self.cat.build_command(CATCommand.FREQUENCY_READ)
        response = self.serial.send_and_receive(cmd)
        
        is_ok, data = self.cat.parse_response(response, expected_command=CATCommand.FREQUENCY_READ)
        if not is_ok or len(data) < 5:
            if response:
                print(f"Failed to read frequency. Raw response: {response.hex(' ')}")
            else:
                print("Failed to read frequency: no response from radio")
            return 0.0
        
        freq_hz = self.cat.bcd_to_frequency(data[:5])
        return freq_hz / 1_000_000  # Convert to MHz
    
    def set_frequency(self, frequency_mhz: float) -> bool:
        """
        Set receiver frequency.
        
        Args:
            frequency_mhz: Frequency in MHz
            
        Returns:
            True if successful
        """
        if not self.is_connected():
            print("Not connected to receiver")
            return False
        
        freq_hz = int(frequency_mhz * 1_000_000)
        freq_bcd = self.cat.frequency_to_bcd(freq_hz)
        
        cmd = self.cat.build_command(CATCommand.FREQUENCY_SET, freq_bcd)
        response = self.serial.send_and_receive(cmd)
        
        is_ok, _ = self.cat.parse_response(response)
        return is_ok
    
    def get_mode(self) -> str:
        """
        Get current operating mode.
        
        Returns:
            Mode name ('LSB', 'USB', 'AM', 'CW', 'RTTY', 'FM', or 'Unknown')
        """
        if not self.is_connected():
            return "Unknown"
        
        cmd = self.cat.build_command(CATCommand.MODE_READ)
        response = self.serial.send_and_receive(cmd)
        
        is_ok, data = self.cat.parse_response(response, expected_command=CATCommand.MODE_READ)
        if not is_ok or len(data) < 1:
            if response:
                print(f"Failed to read mode. Raw response: {response.hex(' ')}")
            else:
                print("Failed to read mode: no response from radio")
            return "Unknown"
        
        mode_byte = data[0]
        mode_names = {
            0x00: 'LSB',
            0x01: 'USB',
            0x02: 'AM',
            0x03: 'CW',
            0x04: 'RTTY',
            0x05: 'FM',
            0x06: 'WFM'
        }
        
        return mode_names.get(mode_byte, 'Unknown')
    
    def set_mode(self, mode: IcomMode) -> bool:
        """
        Set operating mode.
        
        Args:
            mode: IcomMode value
            
        Returns:
            True if successful
        """
        if not self.is_connected():
            return False
        
        cmd = self.cat.build_command(CATCommand.MODE_SET, bytes([mode]))
        response = self.serial.send_and_receive(cmd)
        
        is_ok, _ = self.cat.parse_response(response)
        return is_ok
    
    def get_status(self) -> dict:
        """
        Get receiver status (frequency and mode).
        
        Returns:
            Dictionary with 'frequency' and 'mode' keys
        """
        return {
            'frequency': self.get_frequency(),
            'mode': self.get_mode()
        }
