"""Sensor entities."""

from abc import ABC, abstractmethod
from enum import Enum
import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ._entity_description.sensor_entity_description import SolArkSensorEntityDescription
from .config.config_sensor import ConfigSensor
from .const import FORMAT_TIME_OF_USE_SENSORS_24HOUR
from .data import SolArkData
from .map.entry.map_entry_data_type import SensorValue
from .map.entry.sensor_class import SensorClass
from .map.entry.sensor_map_entry import SensorMapEntry

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> bool:
    """Set up sensors from a config entry."""
    runtime_data: SolArkData = entry.runtime_data

    # Retain the callback so additional sensors can be added later.
    # Currently used by options switches to enable or disable groups of entities.
    # Calling the callback causes an immediate ui update on the values of the sensors.
    runtime_data.sensor_add_entities = async_add_entities

    # Create in-memory binary sensor entity instances from descriptions.
    entities = _create_sensor_entities(
        runtime_data,
        runtime_data.descriptions_of_type(SolArkSensorEntityDescription),
    )

    async_add_entities(entities)
    return True


def _create_sensor_entities(
    runtime_data: SolArkData,
    entity_descriptions: list[SolArkSensorEntityDescription],
) -> list[SolArkSensorEntity]:
    """Create in-memory sensor entity instances from descriptions."""
    entities = []

    for entity_description in entity_descriptions:
        entity_cls: type[SolArkSensorEntity] = _get_sensor_class(entity_description.sensor_class)

        entities.append(entity_cls(runtime_data, entity_description))

    return entities


def add_sensor_entities(runtime_data: SolArkData, keys: set[str]) -> None:
    """Add in-memory sensor entities matching the requested keys."""
    if runtime_data.sensor_add_entities is None:
        raise RuntimeError("Sensor entity callback has not been initialized")

    descriptions = [
        description for description in runtime_data.descriptions_of_type(SolArkSensorEntityDescription) if description.key in keys
    ]

    if not descriptions:
        return

    entities = _create_sensor_entities(runtime_data, descriptions)

    if entities:
        runtime_data.sensor_add_entities(entities)


class SensorDynamicValueSet(Enum):
    """Values for sensor state.

    The value set in the sensor sets the _attr_translation_key attribute
    which is then used to pull the values from the translation file.
    """

    BATTERY_MEASUREMENT_MODE = "battery_measurement_mode_values"
    ENABLED_DISABLED = "enabled_disabled_values"
    GENERATOR_RELAY = "generator_relay_values"
    GRID_RELAY = "grid_relay_values"
    TIME_OF_USE_CHARGE_SELL = "time_of_use_charge_sell_values"


class SolArkSensorEntity(SensorEntity, ABC):
    """Base sensor entity: metadata + shared setup only.

    All sensor classes used in a SensorMap must inherit from this.
    """

    sensor_dynamic_values: SensorDynamicValueSet | None = None

    def __init__(self, runtime_data: SolArkData, description: SolArkSensorEntityDescription) -> None:
        """Initialize the sensor entity."""
        self.runtime_data = runtime_data
        self.entity_description: SolArkSensorEntityDescription = description

        # TODO - Go through all _attr_ properties and determine if the base EntityDescription already handles them.
        self._attr_name = f"{runtime_data.name} {description.name_prefix}{description.name}"
        self._attr_unique_id = f"{runtime_data.name}_{description.key}"
        self._attr_device_info = runtime_data.device_info
        self._attr_exclude_from_recorder = description.exclude_from_recorder
        self._attr_should_poll = description.should_poll

        # Get values from the translation file for the on/off states if a dynamic value set is provided.
        if self.sensor_dynamic_values is not None:
            self._attr_translation_key = self.sensor_dynamic_values.value

    @property
    def entry_class(self) -> type[SensorMapEntry]:
        """Return the map entry class that defines this sensor."""
        return self.entity_description.entry_class

    @property
    def native_value(self) -> Any | None:
        """Return the raw sensor value."""
        return self.data_value

    @property
    def icon(self) -> str | None:
        """Return the mapped icon or the entity description icon."""
        icon = self.entry_class.dynamic_icon(self.data_value)
        if icon is not None:
            return icon
        return self.entity_description.icon

    @property
    @abstractmethod
    def data_value(self):
        """Return the raw value used by this sensor."""


class SolArkCoordinatorSensor(CoordinatorEntity, SolArkSensorEntity):
    """Sensors backed by coordinator data."""

    runtime_data: SolArkData

    def __init__(
        self,
        runtime_data: SolArkData,
        description: SolArkSensorEntityDescription,
    ):
        """Initialize a sensor backed by coordinator data."""
        SolArkSensorEntity.__init__(self, runtime_data, description)
        CoordinatorEntity.__init__(self, runtime_data.coordinator)

    @property
    def data(self):
        """Return the current coordinator data."""
        return self.coordinator.data

    @property
    def data_value(self):
        """Return this sensor's value from coordinator data."""
        data = self.data
        if data is None:
            return None
        return data.get(self.entity_description.key)

    @property
    def available(self) -> bool:
        """Report unavailable when the inverter data cache is absent or stale."""
        cached_data = self.runtime_data.last_data_updated
        return (
            self._coordinator_is_available()
            and bool(cached_data.data)
            and cached_data.age.total_seconds() < self.runtime_data.config_data.max_stale_data_age_seconds
        )

    def _coordinator_is_available(self) -> bool:
        """Return Home Assistant's coordinator availability state."""
        return super().available

    async def async_added_to_hass(self) -> None:
        """Handler for when entities are added (or enabled) to HomeAssistant."""
        await super().async_added_to_hass()
        return

        # TODO - Look at adding modbus read for the newly enabled (or added) sensor.
        # Probably cue a read with a timer to get all values added while the timer was running.

        _LOGGER.debug("Sensor added to hass: %s", self.name)

        # Republish the existing value so the newly enabled entity gets an update.
        data = self.coordinator.data
        if data is None:
            return

        key = self.entity_description.key
        value = data.get(key)

        if value is None:
            # Read from modbus
            pass
        else:
            self.coordinator._publish_partial_update({key: value})


class SolArkStaticValueSensor(SolArkSensorEntity):
    """Sensor with a static value."""

    _attr_native_value: SensorValue = None

    @property
    def data_value(self):
        """Static value sensors just return None."""
        return None

    @property
    def native_value(self) -> SensorValue:
        """Return the configured static value."""
        if self._attr_native_value is None:
            raise RuntimeError(f"The sensor '{self._attr_name}' is a {type(self).__name__}, so '_attr_native_value' must be set.")
        return self._attr_native_value


class SolArkConfigSensor(SolArkStaticValueSensor):
    """Sensor exposing configuration data."""

    def __init__(
        self,
        runtime_data: SolArkData,
        description: SolArkSensorEntityDescription,
    ):
        """Initialize a sensor exposing integration configuration."""
        super().__init__(runtime_data, description)
        self._attr_native_value = runtime_data.name
        # TODO Possibly remove icon from the list of extra attributes.
        self.extra_state_attributes = ConfigSensor.get_data(runtime_data.config_entry)


class SolArkMetricsSensor(SolArkCoordinatorSensor):
    """Sensor to handle coordinator metrics."""

    @property
    def available(self) -> bool:
        """Keep coordinator metrics available even if inverter data is stale."""
        return self._coordinator_is_available()


class SolArkTimeOfUse_TimeSensor(SolArkCoordinatorSensor):
    """Sensor formatting a Time of Use time value."""

    @property
    def native_value(self) -> str | None:
        """Format the time-of-use register value as a clock time."""
        raw_value = self.data.get(self.entity_description.key) if self.data else None
        if not isinstance(raw_value, int):
            return None

        hours = raw_value // 100
        minutes = raw_value % 100
        suffix = ""

        if hours > 23 or minutes > 59:
            return f"Invalid: {raw_value}"

        if not FORMAT_TIME_OF_USE_SENSORS_24HOUR:
            suffix += " "
            suffix += "AM" if hours < 12 else "PM"
            hours = hours % 12
            if hours == 0:
                hours = 12

        return f"{hours}:{minutes:02d}{suffix}"


class SolArkTimeOfUse_ChargeSellSensor(SolArkCoordinatorSensor):
    """Sensor formatting a Time of Use time value."""

    sensor_dynamic_values = SensorDynamicValueSet.TIME_OF_USE_CHARGE_SELL


class SolArkEnabledDisabledSensor(SolArkCoordinatorSensor):
    """Sensor formatting a Time of Use time value."""

    sensor_dynamic_values = SensorDynamicValueSet.ENABLED_DISABLED


# TODO - This class might not add any functionality. Check it. Can we use device_type?
class SolArkDateTimeSensor(SolArkCoordinatorSensor):
    """Sensor formatting a datetime value."""

    @property
    def native_value(self) -> str | None:
        """Format the sensor timestamp for display."""
        dt = self.data.get(self.entity_description.key) if self.data else None
        if dt is None:
            return None
        return dt.strftime("%Y-%m-%d %H:%M:%S")


class SolArkGeneratorRelaySensor(SolArkCoordinatorSensor):
    """Sensor formatting a datetime value."""

    sensor_dynamic_values = SensorDynamicValueSet.GENERATOR_RELAY


class SolArkGridRelaySensor(SolArkCoordinatorSensor):
    """Sensor formatting a datetime value."""

    sensor_dynamic_values = SensorDynamicValueSet.GRID_RELAY


class SolArkBatteryMeasurementModeSensor(SolArkCoordinatorSensor):
    """Sensor formatting a datetime value."""

    sensor_dynamic_values = SensorDynamicValueSet.BATTERY_MEASUREMENT_MODE


SENSOR_CLASS_MAP = {
    SensorClass.BATTERY_MEASUREMENT_MODE: SolArkBatteryMeasurementModeSensor,
    SensorClass.CONFIG: SolArkConfigSensor,
    SensorClass.COORDINATOR: SolArkCoordinatorSensor,
    SensorClass.DATETIME: SolArkDateTimeSensor,
    SensorClass.ENABLED_DISABLED: SolArkEnabledDisabledSensor,
    SensorClass.GENERATOR_RELAY: SolArkGeneratorRelaySensor,
    SensorClass.GRID_RELAY: SolArkGridRelaySensor,
    SensorClass.METRICS: SolArkMetricsSensor,
    SensorClass.STATIC_VALUE: SolArkStaticValueSensor,
    SensorClass.TIME_OF_USE_CHARGE_SELL: SolArkTimeOfUse_ChargeSellSensor,
    SensorClass.TIME_OF_USE_TIME: SolArkTimeOfUse_TimeSensor,
}


def _get_sensor_class(
    sensor_class: SensorClass,
) -> type[SolArkSensorEntity]:
    """Return the sensor entity class for a sensor class."""
    try:
        return SENSOR_CLASS_MAP[sensor_class]
    except KeyError as err:
        raise ValueError(f"Unhandled SensorClass: {sensor_class}. SENSOR_CLASS_MAP is incomplete.") from err
