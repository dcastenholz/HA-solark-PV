"""Provides a container for encoded register values."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class RegisterMapEntryProtocol(Protocol):
    """Describe the attributes required from a register map entry."""

    key: str
    address: int


@dataclass(slots=True)
class RegisterValues[TEntry: RegisterMapEntryProtocol]:
    """Store encoded register values associated with a register map entry."""

    entry: TEntry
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
