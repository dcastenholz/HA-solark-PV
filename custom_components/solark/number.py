"""Configuration numbers for Sol-Ark."""

from __future__ import annotations

from abc import abstractmethod

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .config.config_option import SolArkOptionEntityMixin
from .config.config_schema import CONF_OPTION_MAX_REGISTERS_PER_READ
from .const import (
    DEFAULT_MAX_REGISTERS_PER_READ,
    MAX_MAX_REGISTERS_PER_READ,
    MIN_MAX_REGISTERS_PER_READ,
)
from .data import SolArkData


async def async_setup_entry(
    hass,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Sol-Ark configuration numbers."""
    runtime_data: SolArkData = entry.runtime_data

    numbers = [
        SolArkMaxRegistersPerReadNumber(entry, runtime_data.device_info),
    ]

    async_add_entities(numbers)


class SolArkOptionNumber(SolArkOptionEntityMixin, NumberEntity):
    """Base class for Sol-Ark configuration numbers."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_entity_registry_enabled_default = True
    _attr_mode = NumberMode.BOX
    _attr_native_step = 1

    option_key: str
    default_value: int
    reload_after_edit: bool = False

    def __init__(self, entry: ConfigEntry, device_info) -> None:
        """Initialize the number entity."""
        super().__init__(entry, device_info)

        self._entry: ConfigEntry = entry
        self._attr_unique_id = f"{entry.entry_id}_{self.option_key}"

    @property
    def native_value(self) -> float:
        """Return the configured value."""
        return int(self._entry.options.get(self.option_key, self.default_value))

    @abstractmethod
    async def async_after_option_changed(self, new_value: int) -> None:
        """Override to handle option changed."""

    async def async_set_native_value(self, value: float) -> None:
        """Save the new value and optionally reload the integration."""

        old_value = self.native_value
        new_value = int(value)
        self.async_after_option_changed(new_value)
        self._log_option_change(old_value, new_value)

        self.hass.config_entries.async_update_entry(
            self._entry,
            options={**self._entry.options, self.option_key: int(value)},
        )

        await self.async_after_option_changed(new_value)

        self.async_write_ha_state()

        if self.reload_after_edit:
            await self.hass.config_entries.async_reload(self._entry.entry_id)


class SolArkMaxRegistersPerReadNumber(SolArkOptionNumber):
    """Set the maximum number of registers read in one Modbus request."""

    option_key = CONF_OPTION_MAX_REGISTERS_PER_READ
    default_value = DEFAULT_MAX_REGISTERS_PER_READ
    _attr_translation_key = "max_registers_per_read"
    _attr_native_min_value = MIN_MAX_REGISTERS_PER_READ
    _attr_native_max_value = MAX_MAX_REGISTERS_PER_READ

    async def async_after_option_changed(self, new_value: int):
        self.runtime_data.modbus_client.max_registers_per_read = new_value
