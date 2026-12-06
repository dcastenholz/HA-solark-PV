"""Sensor entities."""

import logging
from abc import ABC, abstractmethod
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ._entity_description.register_value_types import SensorValue
from ._sensor.sensor_class import SensorClass
from ._sensor.sensor_entity_description import SolArkSensorEntityDescription
from .config.config_sensor import ConfigSensor
from .const import FORMAT_TOU_SENSORS_24HOUR
from .data import SolArkData
from .entry_map.sensor_entry import BaseSensorEntry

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

    entities = _create_sensor_entities(
        runtime_data,
        runtime_data.descriptions_of_type(SolArkSensorEntityDescription),
    )

    async_add_entities(entities)
    return True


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


def _create_sensor_entities(
    runtime_data: SolArkData,
    descriptions: list[SolArkSensorEntityDescription],
) -> list[SolArkSensorEntity]:
    """Create in-memory sensor entity instances from descriptions."""
    entities = []

    for description in descriptions:
        entity_cls = _get_sensor_class(description.sensor_class)
        entities.append(entity_cls(runtime_data, description))

    return entities


class SolArkSensorEntity(SensorEntity, ABC):
    """Base sensor entity: metadata + shared setup only.

    All sensor classes used in a SensorMap must inherit from this.
    """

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

    @property
    def entry_class(self) -> type[BaseSensorEntry]:
        return self.entity_description.entry_class

    @property
    def icon(self) -> str | None:
        icon = self.entry_class.dynamic_icon(self.data_value)
        if icon is not None:
            return icon
        return self.entity_description.icon

    @property
    def native_value(self) -> Any | None:
        value = self.entry_class.dynamic_native_value(self.data_value)
        if value is not None:
            return value
        return self.data_value

    @property
    @abstractmethod
    def data_value(self):
        pass


class SolArkCoordinatorEntity(CoordinatorEntity, ABC):
    """Adds coordinator data access only."""

    @property
    def data(self):
        return self.coordinator.data

    @property
    def data_value(self):
        data = self.data
        if data is None:
            return None
        return data.get(self.entity_description.key)

    @property
    def available(self) -> bool:
        return super().available

    async def async_added_to_hass(self) -> None:
        """Call when coordinator entities are added."""
        await super().async_added_to_hass()


class SolArkCoordinatorSensor(SolArkCoordinatorEntity, SolArkSensorEntity):
    """Sensors backed by coordinator data."""

    def __init__(
        self,
        runtime_data: SolArkData,
        description: SolArkSensorEntityDescription,
    ):
        SolArkSensorEntity.__init__(self, runtime_data, description)
        SolArkCoordinatorEntity.__init__(self, runtime_data.coordinator)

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
        return None

    @property
    def native_value(self) -> SensorValue:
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
        super().__init__(runtime_data, description)
        self._attr_native_value = runtime_data.name
        self.extra_state_attributes = ConfigSensor.get_data(runtime_data.config_entry)


class SolArkMetricsSensor(SolArkCoordinatorSensor):
    """Sensor to handle coordinator metrics."""


class SolArkTOU_TimeSensor(SolArkCoordinatorSensor):
    """Sensor formatting a TOU time value."""

    @property
    def native_value(self) -> str | None:
        raw_value = self.data.get(self.entity_description.key) if self.data else None
        if not isinstance(raw_value, int):
            return None

        hours = raw_value // 100
        minutes = raw_value % 100
        suffix = ""

        if hours > 23 or minutes > 59:
            return f"Invalid: {raw_value}"

        if not FORMAT_TOU_SENSORS_24HOUR:
            suffix += " "
            suffix += "AM" if hours < 12 else "PM"
            hours = hours % 12
            if hours == 0:
                hours = 12

        return f"{hours}:{minutes:02d}{suffix}"


class SolArkDateTimeSensor(SolArkCoordinatorSensor):
    """Sensor formatting a datetime value."""

    @property
    def native_value(self) -> str | None:
        dt = self.data.get(self.entity_description.key) if self.data else None
        if dt is None:
            return None
        return dt.strftime("%Y-%m-%d %H:%M:%S")


SENSOR_CLASS_MAP = {
    SensorClass.STATIC_VALUE: SolArkStaticValueSensor,
    SensorClass.COORDINATOR: SolArkCoordinatorSensor,
    SensorClass.METRICS: SolArkMetricsSensor,
    SensorClass.CONFIG: SolArkConfigSensor,
    SensorClass.TOU_TIME: SolArkTOU_TimeSensor,
    SensorClass.DATETIME: SolArkDateTimeSensor,
}


def _get_sensor_class(
    sensor_class: SensorClass,
) -> type[SolArkSensorEntity]:
    """Return the sensor entity class for a sensor class."""
    try:
        return SENSOR_CLASS_MAP[sensor_class]
    except KeyError as err:
        raise ValueError(f"Unhandled SensorClass: {sensor_class}. SENSOR_CLASS_MAP is incomplete.") from err
