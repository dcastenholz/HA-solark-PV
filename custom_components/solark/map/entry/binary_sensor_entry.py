"""Binary sensor map entries for SolArk entities."""

from collections.abc import Callable
import logging
from typing import TYPE_CHECKING, Any, Self, TypedDict, Unpack

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.const import EntityCategory

from ..._binary_sensor.binary_sensor_dynamic_value_set import BinarySensorDynamicValueSet
from ..._binary_sensor.binary_sensor_entity_description import SolArkBinarySensorEntityDescription
from ..._binary_sensor.binary_sensor_mixin import BinarySensorMixin
from ...coordinator.coordinator_metrics import CoordinatorMetrics
from .base_entry import BaseMapEntry, BaseMapEntryOptionalArgs
from .base_register_map_entry import BaseRegisterMapEntry

if TYPE_CHECKING:
    from ...data import SolArkData


_LOGGER = logging.getLogger(__name__)


class BinarySensorEntryOptional(BaseMapEntryOptionalArgs, TypedDict, total=False):
    """Optional keyword arguments for binary sensor map entries."""

    device_class: BinarySensorDeviceClass
    binary_sensor_dynamic_values: BinarySensorDynamicValueSet


class BaseBinarySensorEntry(BaseMapEntry[SolArkBinarySensorEntityDescription, bool], BinarySensorMixin):
    """Base class for all binary sensor map entries."""

    ENTITY_CLASS: str = "SolArkBinarySensor"

    def __init__(self, key: str, name: str, **kwargs: Unpack[BinarySensorEntryOptional]) -> None:
        """Initialize the binary sensor entry."""
        super().__init__(key, name, **kwargs)


class RegisterBoolEntry(BaseRegisterMapEntry[SolArkBinarySensorEntityDescription, bool], BinarySensorMixin):
    """Class for all modbus register backed boolean sensors."""

    @property
    def register_length(self) -> int:
        """The register count."""
        return 1


# ----------------------------
# Binary
# ----------------------------
class BinaryProblemEntry(BaseBinarySensorEntry):
    """Binary sensor entry that reports a problem state."""

    DEFAULTS = {
        "device_class": BinarySensorDeviceClass.PROBLEM,
    }


class MetricsSuccessFailureEntry(BaseBinarySensorEntry):
    """Binary sensor entry backed by coordinator metric success values."""

    ENTITY_CLASS = "SuccessFailureBinarySensor"

    DEFAULTS = {
        "icon": "mdi:information-outline",
        "entity_category": EntityCategory.DIAGNOSTIC,
        "name_prefix": "Metric: ",
    }

    DynamicIcon: dict[bool, str] = {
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
