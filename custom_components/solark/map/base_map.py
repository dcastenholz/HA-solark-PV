"""Base map container for SolArk map entries."""

from abc import ABC
from collections.abc import Iterator
import logging
from typing import TYPE_CHECKING, Any, ClassVar, TypeVar, cast

from homeassistant.const import EntityCategory
from homeassistant.helpers.entity import EntityDescription

from .._entity_description.register_value_types import SensorValue
from .entry.base_entry import BaseMapEntry

_LOGGER = logging.getLogger(__name__)

TEntry = TypeVar("TEntry", bound=BaseMapEntry)
TFilter = TypeVar("TFilter", bound=EntityDescription)

if TYPE_CHECKING:
    from ..data import SolArkData


class BaseMap[TEntry](ABC):
    """Generic base class for entry-based maps using class attribute collection."""

    _entry_type: ClassVar[type[Any]]
    _class_entries: ClassVar[list[Any]]

    _entries: list[TEntry]
    runtime_data: SolArkData

    def __init__(self, runtime_data: SolArkData):
        """Initialize the map from collected class entries."""
        self.runtime_data = runtime_data

        self._entries: list[TEntry] = cast(
            list[TEntry],
            list(self.__class__._class_entries),
        )

        self._error = False

        self._sort()
        self.validate()

    def __init_subclass__(cls, **kwargs):
        """Collect entry attributes when a map subclass is defined."""
        super().__init_subclass__(**kwargs)

        entry_type = getattr(cls, "_entry_type", None)
        if not isinstance(entry_type, type):
            raise TypeError(f"{cls.__name__} must define _entry_type")

        cls._class_entries = cls._collect_entries(cls.__mro__, entry_type)

    def _validate_entry(self, entry: BaseMapEntry) -> None:
        for cls in reversed(type(entry).mro()):
            if cls is BaseMapEntry:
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
    def _collect_entries(mro: tuple[type, ...], entry_cls: type[Any]) -> list[TEntry]:
        entries: list[TEntry] = []

        # Collect all map entry attributes from the class and parent classes
        # Walk full inheritance chain
        for base in reversed(mro):
            for value in base.__dict__.values():
                if isinstance(value, entry_cls):
                    entries.append(cast(TEntry, value))

        return entries

    def descriptions_of_type(self, entry_type: type[TFilter]) -> list[TFilter]:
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
    def _sort(self):
        pass

    def _validate(self):
        pass

    # ---- shared API ----
    def __iter__(self) -> Iterator[TEntry]:
        """Iterate over this map's entries."""
        return iter(self._entries)

    @property
    def data(self) -> dict[str, SensorValue]:
        """Return processed sensor values keyed by entity description key."""
        return {entry.entity_description.key: entry.sensor_value for entry in self._entries}
