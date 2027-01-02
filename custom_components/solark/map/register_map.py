"""Class for defining and processing entries that are read from registers."""

from abc import ABC
from collections.abc import Iterator

from ..map.register_range import RegisterRangeEntry
from .entry.register_map_entry import RegisterMapEntry
from .map import Map
from .register_map_values import RegisterMapValues


class RegisterMap(Map[RegisterMapEntry, RegisterMapValues], ABC):
    """Register map may contain only entries that are, or are a subclass of, RegisterMapEntry."""

    _entry_type = RegisterMapEntry

    # ---------- sorting ----------
    def _sort(self):
        self._entries.sort(key=lambda e: e.address)

    # ---------- validation ----------
    def _validate(self):
        # Ensure no overlapping address ranges
        prev = None
        for entry in self._entries:
            if prev is not None:
                prev_end = prev.address + prev.register_length - 1

                if entry.address <= prev_end:
                    raise ValueError(
                        f"Register overlap detected: "
                        f"{prev} [{prev.address}-{prev_end}] overlaps "
                        f"{entry} [{entry.address}-{entry.address + entry.register_length - 1}]"
                    )
            prev = entry

    def is_error(self) -> bool:
        """Return whether an error occurred."""
        return self._error

    def set_error(self, value: bool = True):
        """Set error flag."""
        self._error = value

    def init(self):
        """Initialize the register map before reading registers."""
        self.set_error(False)

    # # TODO - Delete if unused.
    # def get_entry_by_address(self, address: int) -> RegisterMapEntry | None:
    #     """Return the register entry starting at this address, if present."""
    #     return next((entry for entry in self._entries if entry.address == address), None)

    # # TODO - Delete if unused.
    # def get_entry_by_key(self, key: str) -> RegisterMapEntry | None:
    #     """Return the register entry with this entity key, if present."""
    #     return next((entry for entry in self._entries if entry.key == key), None)

    def entries_register_read_in_range(
        self, start: RegisterRangeEntry, end: RegisterRangeEntry | None = None
    ) -> Iterator[RegisterMapEntry]:
        """Yield registers from start to end (inclusive). If end is None, yield only start."""

        end = end or start

        for entry in self._entries:
            if entry.address < start.address:
                continue
            if entry.address > end.address:
                break
            yield entry

    def entries_register_read_at_address_range(self, start_address: int, count: int) -> Iterator[RegisterMapEntry]:
        """Yield entries fully contained within an address range."""
        end_address = start_address + count

        for entry in self._entries:
            if entry.address < start_address:
                continue
            if entry.address + entry.register_length > end_address:
                continue
            if entry.address >= end_address:
                break
            yield entry
