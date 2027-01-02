"""Base class for instance-specific map entry value storage."""

from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from ..map.entry.map_entry import MapEntry

TEntry = TypeVar("TEntry", bound="MapEntry")
TValue = TypeVar("TValue")


class MapValues[TEntry, TValue]:
    """Store runtime values independently for each map instance."""

    def __init__(self) -> None:
        """Initialize an empty collection of map values."""
        self._values: dict[TEntry, TValue] = {}

    def _get(self, entry: TEntry) -> TValue | None:
        """Return the stored value for an entry, or None if unavailable."""
        return self._values.get(entry)

    def get(self, entry: TEntry) -> TValue | None:
        """Return the stored value for an entry, or None if unavailable."""
        return self._values.get(entry)

    def _set(self, entry: TEntry, value: TValue) -> None:
        """Store the value for the specified entry."""
        self._values[entry] = value

    def set(self, entry: TEntry, value: TValue) -> None:
        """Store the value for the specified entry."""
        self._values[entry] = value

    def __getitem__(self, entry: TEntry) -> TValue | None:
        """Return the current value for a map entry, if available."""
        return self._values.get(entry)

    # TODO - This is suspicious. we may want to return None for ergisters that have not been read.
    def require(self, entry: TEntry) -> TValue:
        """Return the stored value, raising if it is unavailable."""
        map_values = self._values

        if map_values is None:
            raise ValueError(f"No map values for map entry: {entry}")

        value = map_values.get(entry)

        # TODO - should we eliminate this method?
        if value is None:
            raise RuntimeError(f"Developer review required: should a missing register value return None instead? Entry: {entry}")

        if value is None:
            raise ValueError(f"No value available for map entry: {entry}")

        return value

    def clear(self) -> None:
        """Remove all stored values."""
        self._values.clear()
