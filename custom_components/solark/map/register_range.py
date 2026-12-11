"""Register range definition."""

from dataclasses import dataclass

from .entry.register_map_entry import RegisterMapEntry


@dataclass(frozen=True)
class RegisterRange:
    """Define a range of Modbus registers."""

    start: RegisterMapEntry
    finish: RegisterMapEntry

    def __init__(
        self,
        start: RegisterMapEntry,
        finish: RegisterMapEntry | None = None,
    ) -> None:
        """Initialize a range, defaulting finish to start."""
        finish = start if finish is None else finish

        if finish.address < start.address:
            raise ValueError("finish cannot precede start")

        object.__setattr__(self, "start", start)
        object.__setattr__(self, "finish", finish)

    @property
    def start_address(self) -> int:
        """Return the starting Modbus address."""
        return self.start.address

    @property
    def finish_address(self) -> int:
        """Return the ending Modbus address."""
        return self.finish.address + self.finish.register_length - 1

    @property
    def register_count(self) -> int:
        """Return the number of Modbus registers in the range."""
        return self.finish_address - self.start_address + 1
