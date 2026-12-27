"""
Icom CAT Protocol implementation.

The Icom CAT (Computer-Aided Transceiver) protocol is a serial command protocol
used to control and query Icom radio equipment.

Protocol Overview:
- Commands are sent as hex byte sequences
- Each command starts with FE FE (frame start)
- Followed by radio address (2 bytes)
- Then the command and data
- Ends with FD (frame end)

Format: FE FE [TO] [FROM] [COMMAND] [DATA...] FD
"""

from typing import Optional, Tuple
from enum import IntEnum


class CATCommand(IntEnum):
    """Common Icom CAT commands"""
    FREQUENCY_SET = 0x05
    FREQUENCY_READ = 0x03
    MODE_SET = 0x06
    MODE_READ = 0x04
    POWER_ON = 0x18
    POWER_OFF = 0x18
    PTT_ON = 0x1C
    PTT_OFF = 0x1C


class IcomMode(IntEnum):
    """Operating modes for Icom radios"""
    LSB = 0x00
    USB = 0x01
    AM = 0x02
    CW = 0x03
    RTTY = 0x04
    FM = 0x05
    WFM = 0x06


class CATProtocol:
    """Handles Icom CAT protocol communication"""
    
    FRAME_START = bytes([0xFE, 0xFE])
    FRAME_END = bytes([0xFD])
    CONTROLLER_ADDRESS = 0xE0
    
    def __init__(self, radio_address: int = 0x78):
        """
        Initialize CAT protocol handler.
        
        Args:
            radio_address: Icom address of the radio (default 0x78 for IC-RX7)
        """
        self.radio_address = radio_address
    
    def build_command(self, command: int, data: bytes = b'') -> bytes:
        """
        Build a CAT command frame.
        
        Args:
            command: CAT command code
            data: Optional data bytes for the command
            
        Returns:
            Complete CAT frame ready to send
        """
        frame = self.FRAME_START
        frame += bytes([self.radio_address, self.CONTROLLER_ADDRESS])
        frame += bytes([command])
        frame += data
        frame += self.FRAME_END
        return frame
    
    def parse_response(self, response: bytes, expected_command: Optional[int] = None) -> Tuple[bool, bytes]:
        """
        Parse a CAT protocol response frame.
        
        Args:
            response: Raw bytes received from radio
            
        Returns:
            Tuple of (is_ok, data) where is_ok is True if command was successful
        """
        if not response or len(response) < 2:
            return False, b''
        
        if response[:2] != self.FRAME_START:
            return False, b''
        
        if response[-1:] != self.FRAME_END:
            return False, b''
        
        # Extract payload after FE FE [TO] [FROM]
        payload = response[4:-1]
        if not payload:
            return False, b''

        # CI-V acknowledge / no-good frames.
        if payload[0] == 0xFB:
            return True, payload[1:]
        if payload[0] == 0xFA:
            return False, payload[1:]

        # Query responses usually return [COMMAND][DATA...].
        if expected_command is not None:
            if payload[0] != expected_command:
                return False, payload
            return True, payload[1:]

        # Fallback: treat unknown non-error frame as data.
        return True, payload
    
    @staticmethod
    def frequency_to_bcd(frequency_hz: int) -> bytes:
        """
        Convert frequency in Hz to BCD (Binary Coded Decimal) format.
        
        Icom uses 5-byte BCD format for frequencies (1 Hz resolution).
        
        Args:
            frequency_hz: Frequency in Hertz
            
        Returns:
            5 bytes in BCD format
        """
        freq_value = frequency_hz
        
        bcd = []
        for _ in range(5):
            two_digits = freq_value % 100
            bcd.append(((two_digits // 10) << 4) | (two_digits % 10))
            freq_value //= 100

        # Icom CI-V frequency payload uses little-endian BCD bytes.
        return bytes(bcd)
    
    @staticmethod
    def bcd_to_frequency(bcd_bytes: bytes) -> int:
        """
        Convert BCD frequency bytes to Hz.
        
        Args:
            bcd_bytes: 5 bytes in BCD format
            
        Returns:
            Frequency in Hertz
        """
        if len(bcd_bytes) != 5:
            raise ValueError("BCD bytes must be 5 bytes long")
        
        freq_value = 0
        multiplier = 1
        for byte in bcd_bytes:
            two_digits = ((byte >> 4) & 0x0F) * 10 + (byte & 0x0F)
            freq_value += two_digits * multiplier
            multiplier *= 100

        return freq_value
