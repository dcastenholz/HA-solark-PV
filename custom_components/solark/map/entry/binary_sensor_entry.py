"""Binary sensor map entries for SolArk entities."""

from collections.abc import Callable
import logging
from typing import TYPE_CHECKING, Any, Self, TypedDict, Unpack

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.const import EntityCategory

from ..._binary_sensor.binary_sensor_mixin import BinarySensorMixin
from ..._entity_description.binary_sensor_entity_description import SolArkBinarySensorEntityDescription
from ...coordinator.coordinator_metrics import CoordinatorMetrics
from .base_map_entry import BaseMapEntry, BaseMapEntryOptionalArgs
from .binary_sensor_entity_type import BinarySensorClass

if TYPE_CHECKING:
    from ...data import SolArkData


_LOGGER = logging.getLogger(__name__)


class BinarySensorEntryOptional(BaseMapEntryOptionalArgs, TypedDict, total=False):
    """Optional keyword arguments for binary sensor map entries."""

    device_class: BinarySensorDeviceClass


class BaseBinarySensorMapEntry(BaseMapEntry[SolArkBinarySensorEntityDescription, bool], BinarySensorMixin):
    """Base class for all binary sensor map entries."""

    DEFAULTS = {
        "sensor_class": BinarySensorClass.DEFAULT_BINARYSENSOR,
    }

    def __init__(self, key: str, name: str, **kwargs: Unpack[BinarySensorEntryOptional]) -> None:
        """Initialize the binary sensor entry."""
        super().__init__(key, name, **kwargs)


# ----------------------------
# Time of Use Enabled
# ----------------------------
class TimeOfUse_EnabledEntry(BaseBinarySensorMapEntry):
    """Sensor entry for overall or per-day time-of-use enabled state.

    The enabled_index parameter selects which bit of the TIMEOFUSE_ENABLED_RAW register to use for the sensor value.
    """

    DEFAULTS = {
        "state_class": None,
        "sensor_class": BinarySensorClass.BINARYSENSOR_ENABLED_DISABLED,
    }

    DynamicIcon = {
        False: "mdi:checkbox-blank-circle-outline",
        True: "mdi:checkbox-marked-circle-outline",
    }

    def __init__(self, *, enabled_index: int, **kwargs):
        """Initialize the time-of-use enabled entry using a single bit from the raw time-of-use enabled register."""
        if enabled_index not in range(8):
            raise ValueError("enabled_index must be between 0 and 7")

        super().__init__(**kwargs)
        self.enabled_index = enabled_index

    def calc_sensor_value(self, runtime_data: SolArkData) -> None:
        """Calculate the enabled state from the selected register bit."""
        self._sensor_value = runtime_data.register_map.TIMEOFUSE_ENABLED_RAW.get_bit(self.enabled_index)

    # @property
    # def day_of_week(self) -> str | None:
    #     """Return the selected weekday, or None for overall enable."""
    #     return self.DAYS_OF_WEEK.get(self.enabled_index)

    # DAYS_OF_WEEK = {
    #     1: "Monday",
    #     2: "Tuesday",
    #     3: "Wednesday",
    #     4: "Thursday",
    #     5: "Friday",
    #     6: "Saturday",
    #     7: "Sunday",
    # }


class MetricsSuccessFailureEntry(BaseBinarySensorMapEntry):
    """Binary sensor entry backed by coordinator metric success values."""

    DEFAULTS = {
        "icon": "mdi:information-outline",
        "entity_category": EntityCategory.DIAGNOSTIC,
        "name_prefix": "Metric: ",
        "sensor_class": BinarySensorClass.BINARYSENSOR_SUCCESS_FAILURE,
    }

    DynamicIcon = {
        True: "mdi:check-circle",
        False: "mdi:alert-circle",
    }

    def __init__(
        self,
        key: str,
        name: str,
        metric: Callable[[CoordinatorMetrics], Any],
    ) -> None:
        """Initialize the metrics success entry."""
        self.metric = metric

        super().__init__(
            key,
            name,
        )

    def calc_sensor_value(self: Self, runtime_data: SolArkData) -> None:
        """Calculate the sensor value from coordinator metrics."""
        self._sensor_value = self.metric(runtime_data.coordinator_metrics)


# ----------------------------
# Binary
# ----------------------------
class BinaryProblemEntry(BaseBinarySensorMapEntry):
    """Binary sensor entry that reports a problem state."""

    DEFAULTS = {
        "device_class": BinarySensorDeviceClass.PROBLEM,
    }
