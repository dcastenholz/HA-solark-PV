"""Store calculated sensor values independently for each sensor map instance.

Sensor map entries define shared sensor metadata, while this class stores
their corresponding runtime values in an instance-specific dictionary.
This prevents values written by one sensor map instance from affecting
another instance that uses the same sensor definitions.
"""

from .entry.map_entry import MapEntry
from .entry.map_entry_data_type import SensorValueType
from .map_values import MapValues


class SensorMapValues(MapValues[MapEntry, SensorValueType]):
    """Manage instance-specific values for sensor map entries."""
