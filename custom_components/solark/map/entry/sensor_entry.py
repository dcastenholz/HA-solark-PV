"""Sensor map entries for SolArk."""

from collections.abc import Callable
import logging
from typing import TYPE_CHECKING, Any, Self

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import EntityCategory

from ..._entity_description.sensor_entity_description import NativeUnit, SolArkSensorEntityDescription
from ..._sensor.sensor_class import SensorClass
from ..._sensor.sensor_mixin import SensorMixin
from ...coordinator.coordinator_metrics import CoordinatorMetrics
from ...map.entry.map_entry_data_type import SensorValueType
from .base_map_entry import BaseMapEntry

if TYPE_CHECKING:
    from ...data import SolArkData


_LOGGER = logging.getLogger(__name__)


class BaseSensorEntry[TSensorValue: SensorValueType](BaseMapEntry[SolArkSensorEntityDescription, TSensorValue], SensorMixin[TSensorValue]):
    """Base class for all sensors."""

    state_class: SensorStateClass | None

    DEFAULTS = {
        "sensor_class": SensorClass.COORDINATOR,
    }


class MetricsEntry(BaseSensorEntry):
    """Sensor entry backed by coordinator metrics."""

    DEFAULTS = {
        "icon": "mdi:information-outline",
        "sensor_class": SensorClass.METRICS,
        "entity_category": EntityCategory.DIAGNOSTIC,
        "name_prefix": "Metric: ",
    }

    def __init__(
        self,
        key: str,
        name: str,
        # TODO - Can this be moved to set_sensor_value???
        metric: Callable[[CoordinatorMetrics], Any],
    ) -> None:
        """Initialize the metrics entry."""
        self.metric = metric

        super().__init__(
            key,
            name,
        )

    def calc_sensor_value(self: Self, runtime_data: SolArkData) -> None:
        """Calculate the sensor value from coordinator metrics."""
        self._sensor_value = self.metric(runtime_data.coordinator_metrics)


# ----------------------------
# Power
# ----------------------------
class PowerEntry(BaseSensorEntry[float]):
    """Sensor entry for power values."""

    DEFAULTS = {
        "native_unit": NativeUnit.WATT,
        "device_class": SensorDeviceClass.POWER,
        "state_class": SensorStateClass.MEASUREMENT,
    }


# ----------------------------
# Energy Total Increasing
# ----------------------------
class EnergyTotalIncreasingCalculatedEntry(BaseSensorEntry[float]):
    """Sensor entry for total increasing energy values."""

    DEFAULTS = {
        "native_unit": NativeUnit.KWH,
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL_INCREASING,
    }


# ----------------------------
# Diagnostic
# ----------------------------
class DiagnosticEntry(BaseSensorEntry[str]):
    """Sensor entry for diagnostic values."""

    DEFAULTS = {
        "icon": "mdi:information-outline",
        "entity_category": EntityCategory.DIAGNOSTIC,
    }


# ----------------------------
# Config
# ----------------------------
class ConfigInfoEntry(BaseSensorEntry[str]):
    """Sensor entry for configuration values."""

    DEFAULTS = {
        "icon": "mdi:information-outline",
        "entity_category": EntityCategory.DIAGNOSTIC,
        "sensor_class": SensorClass.CONFIG,
        "should_poll": False,
        "exclude_from_recorder": True,
    }


# ----------------------------
# Generator Relay
# ----------------------------
class GeneratorRelayEntry(BaseSensorEntry[int]):
    """Sensor entry for generator relay state."""

    DEFAULTS = {
        "state_class": None,
        "sensor_class": SensorClass.GENERATOR_RELAY,
    }

    # This is the most fundamental value that is read from the registers
    _register_value_low_4_bits: int

    DynamicIcon = {
        0: "mdi:electric-switch",
        1: "mdi:electric-switch-closed",
        2: "mdi:connection",
        3: "mdi:generator-portable",
    }

    def calc_sensor_value(self, runtime_data: SolArkData) -> None:
        """Calculate generator relay state from the raw register value."""
        # TODO - Should this be low 2 bits?
        _register_value_low_4_bits = runtime_data.register_map.GEN_RLY_RAW.sensor_value
        self._sensor_value = (_register_value_low_4_bits & 0x0F) if _register_value_low_4_bits is not None else None  # mask low 4 bits


# ----------------------------
# Battery Measurement Mode
# ----------------------------
class BatteryMeasurementModeEntry(BaseSensorEntry[int]):
    """Sensor entry for battery measurement mode."""

    DynamicIcon = {
        0: "mdi:battery-unknown",
        1: "mdi:battery-unknown",
        2: "mdi:battery-off-outline",
    }

    def calc_sensor_value(self, runtime_data: SolArkData) -> None:
        """Calculate battery measurement mode from the raw register value."""
        value = runtime_data.register_map.BATT_MEASURE_MODE_RAW.sensor_value
        self._sensor_value = (value & 0x0F) if value is not None else None  # mask low 4 bits

    DEFAULTS = {
        "state_class": None,
        "sensor_class": SensorClass.BATTERY_MEASUREMENT_MODE,
    }


# ----------------------------
# Date and Time
# ----------------------------
class DateTimeEntry(BaseSensorEntry):
    """Register entry for time-of-use time values."""

    DEFAULTS = {
        "icon": "mdi:calendar-clock",
        "sensor_class": SensorClass.DATETIME,
    }
