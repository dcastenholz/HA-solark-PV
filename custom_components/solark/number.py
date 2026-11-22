"""Configuration numbers for Sol-Ark."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .config.config_schema import CONF_MAX_REGISTERS_PER_READ
from .const import (
    DEFAULT_MAX_REGISTERS_PER_READ,
    MAX_MAX_REGISTERS_PER_READ,
    MIN_MAX_REGISTERS_PER_READ,
)
from .data import SolArkData


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Sol-Ark configuration numbers."""
    runtime_data: SolArkData = entry.runtime_data
    async_add_entities([SolArkMaxRegistersPerReadNumber(entry, runtime_data.device_info)])


class SolArkMaxRegistersPerReadNumber(NumberEntity):
    """Set the maximum number of registers read in one Modbus request."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_name = "Maximum registers per Modbus read"
    _attr_entity_registry_enabled_default = True
    _attr_native_min_value = MIN_MAX_REGISTERS_PER_READ
    _attr_native_max_value = MAX_MAX_REGISTERS_PER_READ
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, entry: ConfigEntry, device_info) -> None:
        """Initialize the number entity."""
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_{CONF_MAX_REGISTERS_PER_READ}"
        self._attr_device_info = device_info

    @property
    def native_value(self) -> float:
        """Return the configured maximum register count."""
        value = self._entry.options.get(
            CONF_MAX_REGISTERS_PER_READ,
            DEFAULT_MAX_REGISTERS_PER_READ,
        )
        return int(value)

    async def async_set_native_value(self, value: float) -> None:
        """Save the new maximum register count."""
        self.hass.config_entries.async_update_entry(
            self._entry,
            options={
                **self._entry.options,
                CONF_MAX_REGISTERS_PER_READ: int(value),
            },
        )

        # Reload so the integration picks up the new option.
        await self.hass.config_entries.async_reload(self._entry.entry_id)
