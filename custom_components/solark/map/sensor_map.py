"""Class for defining and processing entries that are read from registers, or calculated from other entries or static data."""

from .entry.map_entry import MapEntry
from .map import Map
from .map_values import MapValues


class SensorMap[TEntry: MapEntry, TValues: MapValues](Map[TEntry, TValues]):
    """Base class for calculated sensor maps."""

    _entry_type = MapEntry
