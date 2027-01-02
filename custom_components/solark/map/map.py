"""Base map container for SolArk map entries."""

from abc import ABC
from collections.abc import Iterator
from typing import TYPE_CHECKING, Any, ClassVar, cast

from homeassistant.const import EntityCategory
from homeassistant.helpers.entity import EntityDescription

from .entry.map_entry import MapEntry
from .map_values import MapValues

if TYPE_CHECKING:
    from ..data import SolArkData


class Map[TEntry: MapEntry, TValues: MapValues](ABC):
    """Generic base class for entry-based maps using class attribute collection."""

    _entry_type: ClassVar[type[Any]]
    _class_entries: ClassVar[list[Any]]

    _entries: list[TEntry]
    runtime_data: SolArkData
    values: TValues

    def __init__(self, runtime_data: SolArkData, values: TValues) -> None:
        """Initialize the map from collected class entries."""
        self.runtime_data = runtime_data
        self.values = values

        self._entries: list[TEntry] = cast(
            list[TEntry],
            list(self.__class__._class_entries),
        )

        self._error = False

        self._sort()
        self.validate()

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Collect entry attributes when a map subclass is defined."""
        super().__init_subclass__(**kwargs)

        entry_type = getattr(cls, "_entry_type", None)
        if not isinstance(entry_type, type):
            raise TypeError(f"{cls.__name__} must define _entry_type")

        cls._class_entries = cls._collect_entries(cls.__mro__, entry_type)

    @property
    def length(self) -> int:
        """Return the length of the entries list."""
        return len(self._entries)

    def _validate_entry(self, entry: MapEntry) -> None:
        for cls in reversed(type(entry).mro()):
            if cls is MapEntry:
                continue

            if "_validate" not in cls.__dict__:
                continue

            cls.__dict__["_validate"](entry)

    def validate(self) -> None:
        """Full validation pipeline (map + entries)."""

        # 1. map-level validation
        self._validate()

        # 2. entry-level validation (additive via MRO)
        for entry in self._entries:
            self._validate_entry(entry)

    @staticmethod
    def _collect_entries(
        mro: tuple[type, ...],
        entry_cls: type[Any],
    ) -> list[Any]:
        """Collect map entry attributes from the class and its parent classes."""
        entries: list[Any] = []

        # Collect all map entry attributes from the class and parent classes.
        # Walk the full inheritance chain.
        for base in reversed(mro):
            for value in base.__dict__.values():
                if isinstance(value, entry_cls):
                    entries.append(value)

        return entries

    def descriptions_of_type[TFilter: EntityDescription](
        self,
        entry_type: type[TFilter],
    ) -> list[TFilter]:
        """Return entity descriptions matching the requested type."""
        return [
            entry.entity_description
            for entry in self._entries
            # Modern HA does not allow use EntityCategory.CONFIG for sensors.
            if isinstance(entry.entity_description, entry_type) and entry.entity_description.entity_category != EntityCategory.CONFIG
        ]

    # ----------------------------------
    # Override points
    # ----------------------------------
    def _sort(self) -> None:
        """Sort map entries when required."""

    def _validate(self) -> None:
        """Validate map entries when required."""

    # ---- shared API ----
    def __iter__(self) -> Iterator[TEntry]:
        """Iterate over this map's entries."""
        return iter(self._entries)

    # TODO - Get rid of this and return self.values instead?
    @property
    def data(self) -> dict[str, Any]:
        """Return processed sensor values keyed by entity description key."""
        return {entry.entity_description.key: self.values.get(entry) for entry in self._entries}
