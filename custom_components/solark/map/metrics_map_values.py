"""Store metrics values independently for each metrics map instance.

MetricsEntry objects define shared metrics metadata, while this class
stores the corresponding runtime values in an instance-specific dictionary.
This prevents values written by one metrics map instance from affecting
another instance that uses the same metrics definitions.
"""

from .entry.map_entry_data_type import SensorValueType
from .entry.sensor_map_entry import MetricsEntry
from .map_values import MapValues


class MetricsMapValues(MapValues[MetricsEntry, SensorValueType]):
    """Manage instance-specific values for metrics map entries."""
