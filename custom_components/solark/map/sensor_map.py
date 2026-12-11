"""Class for defining and processing entries that are read from registers, or calculated from other entries or static data."""

from abc import ABC

from .entry.map_entry import MapEntry
from .entry.sensor_map_entry import SensorMapEntry
from .map import Map


class SensorMap(Map[SensorMapEntry], ABC):
    """Sensor map may contain entries of any type that is a subclass of MapEntry."""

    _entry_type = MapEntry
