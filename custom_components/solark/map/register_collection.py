"""Collection of SolArk register entries."""

from collections.abc import Iterable, Iterator

from ..const import MIN_MAX_REGISTERS_PER_READ
from ..map.entry.base_register_map_entry import BaseRegisterMapEntry
from ..maps.solark_register_map import SolArkRegisterMap
from .register_range import RegisterRange


class RegisterCollection:
    """Collection of register entries and Modbus register ranges."""

    def __init__(
        self,
        # entries: Iterable[BaseRegisterEntry] | None = None,
        ranges: Iterable[RegisterRange] | None = None,
    ) -> None:
        """Initialize the collection."""
        # self._entries: list[BaseRegisterEntry] = list(entries or [])
        self._ranges: list[RegisterRange] = list(ranges or [])

    def __iter__(self) -> Iterator[BaseRegisterMapEntry]:
        """Iterate over all individual register entries in the collection.

        Include explicitly added entries and all register entries from
        SolArkRegisterMap that are included in any of the collection's defined ranges.
        Deduplicate entries and return them in ascending address order.
        """

        entries = {
            entry.address: entry
            for entry in (
                # *self._entries,
                *(
                    entry
                    for register_range in self._ranges
                    for entry in SolArkRegisterMap.ALL_REGISTER_ENTRIES
                    if (
                        entry.address <= register_range.finish_address
                        and entry.address + entry.register_length - 1 >= register_range.start_address
                    )
                ),
            )
        }
        return iter([entries[address] for address in sorted(entries)])

    # @property
    # def entries(self) -> tuple[BaseRegisterEntry, ...]:
    #     """Return the register entries."""
    #     return tuple(self._entries)

    @property
    def ranges(self) -> tuple[RegisterRange, ...]:
        """Return the explicit register ranges."""
        return tuple(self._ranges)

    @property
    def as_list(self) -> list[BaseRegisterMapEntry]:
        """Return all individual entries, sorted by address."""
        return list(self)

    @property
    def entry_count(self) -> int:
        """Return the number of unique register entries."""
        return len(self.as_list)

    @property
    def register_count(self) -> int:
        """Return the total number of Modbus registers."""
        return sum(entry.register_length for entry in self.as_list)

    # def add_entry(self, entry: BaseRegisterEntry) -> None:
    #     """Add a register entry."""
    #     if entry not in self._entries:
    #         self._entries.append(entry)

    # def add_entries(self, entries: Iterable[BaseRegisterEntry]) -> None:
    #     """Add multiple register entries."""
    #     for entry in entries:
    #         self.add_entry(entry)

    def add_range(self, register_range: RegisterRange) -> None:
        """Add a register range."""
        if register_range not in self._ranges:
            self._ranges.append(register_range)

    # def add(
    #     self,
    #     item: BaseRegisterEntry | RegisterRange | Iterable[BaseRegisterEntry],
    # ) -> None:
    #     """Add an entry, range, or collection of entries."""
    #     if isinstance(item, BaseRegisterEntry):
    #         self.add_entry(item)
    #     elif isinstance(item, RegisterRange):
    #         self.add_range(item)
    #     else:
    #         self.add_entries(item)

    # def remove_entry(self, entry: BaseRegisterEntry) -> None:
    #     """Remove a register entry."""
    #     self._entries.remove(entry)

    # def remove_entries(self, entries: Iterable[BaseRegisterEntry]) -> None:
    #     """Remove multiple register entries."""
    #     for entry in entries:
    #         self.remove_entry(entry)

    # def remove_range(self, register_range: RegisterRange) -> None:
    #     """Remove a register range."""
    #     self._ranges.remove(register_range)

    def clear(self) -> None:
        """Remove all entries and ranges."""
        # self._entries.clear()
        self._ranges.clear()

    def __iter_read_ranges(self) -> Iterator[RegisterRange]:
        """Iterate over contiguous register ranges for Modbus reading."""
        ranges = [
            *self._ranges,
            # *(RegisterRange(entry) for entry in self._entries),
        ]

        if not ranges:
            return

        ordered = sorted(ranges, key=lambda item: item.start_address)
        current = ordered[0]

        for next_range in ordered[1:]:
            if next_range.start_address <= current.finish_address + 1:
                if next_range.finish_address > current.finish_address:
                    current = RegisterRange(current.start, next_range.finish)
            else:
                yield current
                current = next_range

        yield current

    def get_read_ranges(
        self,
        max_registers: int,
        enabled_entries: Iterable[BaseRegisterMapEntry],
    ) -> list[RegisterRange]:
        """Return the minimum number of Modbus read ranges for enabled entries.

        Include only enabled entries covered by the collection's explicit ranges.
        Trim unused registers from the beginning and end of each read and combine
        entries into the fewest possible reads without exceeding max_registers.
        Never split an individual register entry or read outside an explicit range.
        """
        if max_registers < MIN_MAX_REGISTERS_PER_READ:
            raise ValueError(f"max_registers must be greater than or equal to {MIN_MAX_REGISTERS_PER_READ}")

        enabled_entries = sorted(enabled_entries, key=lambda entry: entry.address)

        read_ranges: list[RegisterRange] = []

        for register_range in self.__iter_read_ranges():
            entries = [
                entry for entry in enabled_entries if (register_range.start_address <= entry.address <= register_range.finish_address)
            ]

            if not entries:
                continue

            start = entries[0]
            finish = start

            for entry in entries:
                if entry.register_length > max_registers:
                    raise ValueError(
                        f"Entry at address {entry.address} requires "
                        f"{entry.register_length} registers, exceeding "
                        f"the maximum of {max_registers}"
                    )

                if entry.address + entry.register_length - start.address <= max_registers:
                    finish = entry
                else:
                    read_ranges.append(RegisterRange(start, finish))
                    start = entry
                    finish = entry

            read_ranges.append(RegisterRange(start, finish))

        return read_ranges
