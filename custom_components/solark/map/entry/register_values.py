"""Provides a container for encoded register values."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .map_entry_data_type import SensorValueType

if TYPE_CHECKING:
    from .register_map_entry import RegisterMapEntry


# TODO - Make this singular. Registers 297-310 are the only multi-register values that are read-write.
@dataclass(slots=True)
class RegisterValues[TSensorValue: SensorValueType]:
    """Store encoded register values associated with a register map entry."""

    entry: RegisterMapEntry[TSensorValue]
    values: list[int]

    @property
    def value(self) -> int:
        """Return the encoded value when exactly one register is present."""
        if len(self.values) != 1:
            raise ValueError(
                f"Register map entry '{self.entry.key}' at address "
                f"{self.entry.address} contains {len(self.values)} register "
                "values; a single register value was expected."
            )

        return self.values[0]
