"""
Serial interface for CAT protocol communication.
"""

import serial
import time
from typing import Optional


class SerialInterface:
    """Handles serial port communication for CAT protocol"""
    
    def __init__(self, port: str, baudrate: int = 9600, timeout: float = 1.0):
        """
        Initialize serial connection.
        
        Args:
            port: Serial port (e.g., 'COM3' on Windows, '/dev/ttyUSB0' on Linux)
            baudrate: Baud rate (default 9600)
            timeout: Read timeout in seconds
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial_conn: Optional[serial.Serial] = None
    
    def connect(self) -> bool:
        """
        Open the serial connection.
        
        Returns:
            True if connection successful
        """
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                bytesize=serial.EIGHTBITS
            )
            time.sleep(0.5)  # Wait for port to stabilize
            return self.serial_conn.is_open
        except serial.SerialException as e:
            print(f"Error connecting to {self.port}: {e}")
            return False
    
    def disconnect(self) -> None:
        """Close the serial connection."""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
    
    def send(self, data: bytes) -> bool:
        """
        Send data through serial port.
        
        Args:
            data: Bytes to send
            
        Returns:
            True if send successful
        """
        if not self.serial_conn or not self.serial_conn.is_open:
            print("Serial connection not open")
            return False
        
        try:
            self.serial_conn.write(data)
            self.serial_conn.flush()
            return True
        except serial.SerialException as e:
            print(f"Error sending data: {e}")
            return False
    
    def receive(self, max_bytes: int = 256) -> bytes:
        """
        Receive data from serial port.
        
        Args:
            max_bytes: Maximum bytes to read
            
        Returns:
            Bytes received, empty bytes if no data
        """
        if not self.serial_conn or not self.serial_conn.is_open:
            return b''
        
        try:
            data = self.serial_conn.read_until(expected=b'\xFD', size=max_bytes)
            return data
        except serial.SerialException as e:
            print(f"Error receiving data: {e}")
            return b''
    
    def send_and_receive(self, data: bytes, wait_ms: int = 100) -> bytes:
        """
        Send command and wait for response.
        
        Args:
            data: Command bytes to send
            wait_ms: Milliseconds to wait for response
            
        Returns:
            Response bytes received
        """
        if not self.send(data):
            return b''
        
        time.sleep(wait_ms / 1000.0)

        # CI-V can return an echo frame first (TO=radio), then the actual
        # response frame (TO=controller 0xE0). Prefer the real response.
        deadline = time.time() + self.timeout
        last_frame = b''
        while time.time() < deadline:
            frame = self.receive()
            if not frame:
                continue
            last_frame = frame
            if len(frame) >= 4 and frame[:2] == b'\xFE\xFE' and frame[2] == 0xE0:
                return frame

        return last_frame
    
    def is_connected(self) -> bool:
        """Check if serial port is open."""
        return self.serial_conn is not None and self.serial_conn.is_open
