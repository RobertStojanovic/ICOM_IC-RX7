"""
Tests for CAT protocol implementation.
"""

import unittest
from src.cat_protocol import CATProtocol, CATCommand, IcomMode


class TestCATProtocol(unittest.TestCase):
    
    def setUp(self):
        self.cat = CATProtocol(radio_address=0x78)
    
    def test_build_command_basic(self):
        """Test basic command building"""
        cmd = self.cat.build_command(CATCommand.FREQUENCY_READ)
        self.assertEqual(cmd[0:2], b'\xFE\xFE')
        self.assertEqual(cmd[-1:], b'\xFD')
    
    def test_frequency_to_bcd(self):
        """Test frequency to BCD conversion"""
        # Test 145.500 MHz = 145,500,000 Hz
        bcd = CATProtocol.frequency_to_bcd(145_500_000)
        self.assertEqual(len(bcd), 5)
    
    def test_bcd_to_frequency(self):
        """Test BCD to frequency conversion"""
        # Test round-trip conversion
        original_freq = 145_500_000
        bcd = CATProtocol.frequency_to_bcd(original_freq)
        recovered_freq = CATProtocol.bcd_to_frequency(bcd)
        self.assertEqual(original_freq, recovered_freq)
    
    def test_bcd_conversion_roundtrip_multiple(self):
        """Test multiple frequency conversions"""
        test_frequencies = [
            145_000_000,  # 145.000 MHz
            146_520_000,  # 146.520 MHz
            430_000_000,  # 430.000 MHz
        ]
        
        for freq in test_frequencies:
            bcd = CATProtocol.frequency_to_bcd(freq)
            recovered = CATProtocol.bcd_to_frequency(bcd)
            self.assertEqual(freq, recovered)
    
    def test_parse_response_invalid(self):
        """Test parsing invalid response"""
        is_ok, data = self.cat.parse_response(b'')
        self.assertFalse(is_ok)
        
        is_ok, data = self.cat.parse_response(b'\x00')
        self.assertFalse(is_ok)


if __name__ == '__main__':
    unittest.main()
