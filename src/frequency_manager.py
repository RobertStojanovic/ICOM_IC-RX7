"""
Frequency and memory management for IC-RX7.
"""

from dataclasses import dataclass
from typing import List, Optional
from .cat_protocol import IcomMode


@dataclass
class Memory:
    """Represents a single memory channel"""
    channel: int
    frequency: float  # in MHz
    mode: IcomMode
    name: str = ""
    
    def __str__(self) -> str:
        return f"CH{self.channel:03d}: {self.frequency:.3f} MHz ({self.mode.name}) {self.name}"


class FrequencyManager:
    """Manages frequency and memory channel storage"""
    
    def __init__(self):
        """Initialize frequency manager"""
        self.memories: List[Memory] = []
    
    def add_memory(self, channel: int, frequency: float, mode: IcomMode, name: str = "") -> None:
        """
        Add or update a memory channel.
        
        Args:
            channel: Channel number
            frequency: Frequency in MHz
            mode: Operating mode
            name: Optional channel name
        """
        # Remove existing memory with same channel
        self.memories = [m for m in self.memories if m.channel != channel]
        
        self.memories.append(Memory(channel, frequency, mode, name))
        self.memories.sort(key=lambda m: m.channel)
    
    def get_memory(self, channel: int) -> Optional[Memory]:
        """Get memory by channel number."""
        for m in self.memories:
            if m.channel == channel:
                return m
        return None
    
    def list_memories(self) -> List[Memory]:
        """Get all memories sorted by channel."""
        return sorted(self.memories, key=lambda m: m.channel)
    
    def remove_memory(self, channel: int) -> bool:
        """Remove a memory channel."""
        original_len = len(self.memories)
        self.memories = [m for m in self.memories if m.channel != channel]
        return len(self.memories) < original_len
    
    def clear(self) -> None:
        """Clear all memories."""
        self.memories.clear()
    
    def export_to_csv(self, filename: str) -> None:
        """
        Export memories to CSV file.
        
        Args:
            filename: Output CSV filename
        """
        try:
            with open(filename, 'w') as f:
                f.write("Channel,Frequency,Mode,Name\n")
                for mem in self.list_memories():
                    f.write(f"{mem.channel},{mem.frequency},{mem.mode.name},{mem.name}\n")
        except IOError as e:
            print(f"Error writing to {filename}: {e}")
    
    def import_from_csv(self, filename: str) -> bool:
        """
        Import memories from CSV file.
        
        Args:
            filename: Input CSV filename
            
        Returns:
            True if successful
        """
        try:
            with open(filename, 'r') as f:
                lines = f.readlines()
                if not lines or 'Channel' not in lines[0]:
                    print("Invalid CSV format")
                    return False
                
                for line in lines[1:]:
                    parts = line.strip().split(',')
                    if len(parts) >= 3:
                        channel = int(parts[0])
                        frequency = float(parts[1])
                        mode = IcomMode[parts[2]]
                        name = parts[3] if len(parts) > 3 else ""
                        self.add_memory(channel, frequency, mode, name)
            return True
        except (IOError, ValueError, KeyError) as e:
            print(f"Error reading from {filename}: {e}")
            return False
