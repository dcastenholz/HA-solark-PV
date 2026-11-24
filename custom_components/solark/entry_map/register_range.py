"""Register range definition."""

from dataclasses import dataclass

from .base_entry import BaseRegisterEntry


@dataclass(frozen=True)
class RegisterRange:
    """Define a range of Modbus registers."""

    start: BaseRegisterEntry
    finish: BaseRegisterEntry

    @classmethod
    def single(cls, entry: BaseRegisterEntry) -> "RegisterRange":
        """Define a range containing one register entry."""
        return cls(start=entry, finish=entry)

    @property
    def count(self) -> int:
        """Return the number of registers in the range."""
        return self.finish.address + self.finish.register_length - self.start.address
