"""Register range definition."""

from dataclasses import dataclass

# from ..maps.solark_register_map import SolArkRegisterMap
from .entry.base_register_map_entry import BaseRegisterMapEntry


@dataclass(frozen=True)
class RegisterRange:
    """Define a range of Modbus registers."""

    start: BaseRegisterMapEntry
    finish: BaseRegisterMapEntry | None = None

    def __post_init__(self) -> None:
        """Default the finish entry to the start entry."""
        if self.finish is None:
            object.__setattr__(self, "finish", self.start)

    @property
    def start_address(self) -> int:
        """Return the starting Modbus address."""
        return self.start.address

    @property
    def finish_address(self) -> int:
        """Return the ending Modbus address."""
        return self.finish.address + self.finish.register_length - 1

    # @classmethod
    # def single(cls, entry: BaseRegisterEntry) -> "RegisterRange":
    #     """Define a range containing one entry."""
    #     return cls(start=entry, finish=entry)

    @property
    def register_count(self) -> int:
        """Return the number of Modbus registers in the range."""
        return self.finish_address - self.start_address + 1

    # @property
    # def entry_count(self) -> int:
    #     """Return the number of entries in the range."""
    #     return sum(
    #         1
    #         for entry in SolArkRegisterMap.ALL_REGISTER_ENTRIES
    #         if (entry.address >= self.start_address and entry.address + entry.register_length - 1 <= self.finish_address)
    #     )
