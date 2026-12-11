"""Binary sensor platform for the SolArk integration."""

from enum import Enum
import logging

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from ._entity_description.binary_sensor_entity_description import SolArkBinarySensorEntityDescription
from .data import SolArkData
from .map.entry.binary_sensor_entity_type import BinarySensorClass
from .map.entry.binary_sensor_entry import BaseBinarySensorMapEntry

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    """Set up SolArk binary sensors from the config entry."""
    runtime_data: SolArkData = entry.runtime_data

    entities = []

    # Create in-memory binary sensor entity instances from descriptions.
    for entity_description in runtime_data.descriptions_of_type(SolArkBinarySensorEntityDescription):
        entity_cls = BINARY_SENSOR_CLASS_MAP[entity_description.sensor_class]
        entities.append(entity_cls(runtime_data, entity_description))

    async_add_entities(entities)
    return True


class BinarySensorDynamicValueSet(Enum):
    """Value pairs for binary sensor state.

    The value set in the binary sensor sets the _attr_translation_key attribute
    which is then used to pull the values for on and off from the translation file.
    """

    ENABLED_DISABLED = "enabled_disabled_dynamic_values"
    SUCCESS_FAILURE = "success_failure_dynamic_values"


# TODO - This whole class and associated platform setup should go away unless we acutally want the On/Off behavior.
# Most uses require setting a custom display value, which is not directly supported except through the device_class, which is not ideal.
# We should consider adding a dynamic_display_value function to the entry class that can be used to override the
# display value based on the raw value and runtime data, similar to the dynamic_icon function that we already have for icons.
class SolArkBinarySensor(BinarySensorEntity):
    """Represent a SolArk binary sensor entity."""

    binary_sensor_dynamic_values: BinarySensorDynamicValueSet | None = None

    def __init__(self, runtime_data: SolArkData, description: SolArkBinarySensorEntityDescription):
        """Initialize the binary sensor entity."""
        self.runtime_data = runtime_data
        self.entity_description: SolArkBinarySensorEntityDescription = description

        # Setting the entity_description on a BinarySensorEntity handles most properties,
        # but some need to be set specifically or modified
        # TODO - Go through all _attr_ properties and determine if the base EntityDescription already handles them.
        self._attr_name = f"{runtime_data.name} {description.name_prefix}{description.name}"
        self._attr_unique_id = f"{runtime_data.name}_{description.key}"
        self._attr_device_info = runtime_data.device_info
        self._attr_exclude_from_recorder = description.exclude_from_recorder
        self._attr_should_poll = description.should_poll
        self._attr_device_class = description.device_class

        # Get values from the translation file for the on/off states if a dynamic value set is provided.
        if self.binary_sensor_dynamic_values is not None:
            self._attr_translation_key = self.binary_sensor_dynamic_values.value

    @property
    def entry_class(self) -> type[BaseBinarySensorMapEntry]:
        """Return the map entry class that created this entity."""
        return self.entity_description.entry_class

    @property
    def data_value(self) -> bool:
        """Return this entity's latest coordinator value."""
        return self.data.get(self.entity_description.key)

    @property
    def data(self):
        """Return the latest coordinator data."""
        return self.runtime_data.coordinator.data

    @property
    def is_on(self) -> bool | None:
        """Return whether the binary sensor is on or off."""

        if self.data is None:
            return None

        value = self.data_value

        if value is None:
            return None

        # fallback: assume raw boolean/int
        return bool(value)

    @property
    def icon(self) -> str | None:
        """Return the dynamic icon when available."""
        icon = self.entry_class.dynamic_icon(self.data_value)
        if icon is not None:
            # _LOGGER.debug("Using dynamic icon %r for sensor %s with data value %r", icon, self._attr_name, self.data_value)
            return icon
        return self.entity_description.icon


class SuccessFailureBinarySensor(SolArkBinarySensor):
    """Represent a SolArk binary sensor entity."""

    binary_sensor_dynamic_values = BinarySensorDynamicValueSet.SUCCESS_FAILURE


class EnabledDisabledBinarySensor(SolArkBinarySensor):
    """Represent a SolArk binary sensor entity."""

    binary_sensor_dynamic_values = BinarySensorDynamicValueSet.ENABLED_DISABLED


"""Map the ENTITY_CLASS attribute of the entity description to the sensor class instantiated."""
BINARY_SENSOR_CLASS_MAP = {
    BinarySensorClass.DEFAULT_BINARYSENSOR: SolArkBinarySensor,
    BinarySensorClass.BINARYSENSOR_SUCCESS_FAILURE: SuccessFailureBinarySensor,
    BinarySensorClass.BINARYSENSOR_ENABLED_DISABLED: EnabledDisabledBinarySensor,
}
