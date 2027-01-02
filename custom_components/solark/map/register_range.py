"""Register range definition."""

from dataclasses import dataclass
from typing import Protocol


class RegisterRangeEntry(Protocol):
    """Register entry properties required by a register range."""

    @property
    def address(self) -> int: ...

    @property
    def register_length(self) -> int: ...


@dataclass(frozen=True)
class RegisterRange:
    """Define a range of Modbus registers."""

    _start: RegisterRangeEntry
    _finish: RegisterRangeEntry

    def __init__(
        self,
        start: RegisterRangeEntry,
        finish: RegisterRangeEntry | None = None,
    ) -> None:
        """Initialize a range, defaulting finish to start."""
        finish = start if finish is None else finish

        if finish.address < start.address:
            raise ValueError("finish cannot precede start")

        object.__setattr__(self, "_start", start)
        object.__setattr__(self, "_finish", finish)

    @property
    def start(self) -> RegisterRangeEntry:
        """Return the starting register map entry."""
        return self._start

    @property
    def finish(self) -> RegisterRangeEntry:
        """Return the finishing register map entry."""
        return self._finish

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
