"""Class for setting bits in an existing register value."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SetBitValues:
    """Bit values to apply to an existing register value."""

    value: int
    bitmask: int

    def set_bit(self, bit_index: int, bit_value: bool) -> SetBitValues:
        """Set or clear a bit in the requested values and mask."""
        bit = 1 << bit_index

        new_value = self.value | bit if bit_value else self.value & ~bit
        new_bitmask = self.bitmask | bit

        return SetBitValues(value=new_value, bitmask=new_bitmask)

    def apply(self, current_value: int) -> int:
        """Apply the specified bits while preserving all other bits."""
        return (current_value & ~self.bitmask) | (self.value & self.bitmask)
