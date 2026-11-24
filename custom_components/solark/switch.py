"""Configuration switches for Sol-Ark."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.entity_registry import RegistryEntryDisabler, async_get

from .config.config_option import SolArkOptionEntityMixin
from .config.config_schema import (
    CONF_OPTION_ENABLE_EXTENDED_DATA_METRICS,
    CONF_OPTION_ENABLE_REGISTER_WRITES,
    CONF_OPTION_READ_TIME_OF_USE_REGISTERS,
)
from .data import SolArkData
from .helpers.base_entry_list import BaseEntryList
from .sensor import add_sensor_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Sol-Ark configuration entities."""
    runtime_data: SolArkData = entry.runtime_data

    switches = [
        SolArkTimeOfUseEnabledSwitch(entry, runtime_data.device_info),
        SolArkRegisterWritesEnabledSwitch(entry, runtime_data.device_info),
        SolArkExtendedDataMetricsEnabledSwitch(entry, runtime_data.device_info),
    ]

    for switch in switches:
        switch.sync_entities(runtime_data, switch.is_on)

    async_add_entities(switches)


class SolArkOptionSwitch(SolArkOptionEntityMixin, SwitchEntity):
    """Base class for Sol-Ark option switches."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_entity_registry_enabled_default = True

    option_key: str
    reload_after_edit: bool = False

    def __init__(self, entry: ConfigEntry, device_info) -> None:
        """Initialize the option switch."""
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_{self.option_key}"
        self._attr_device_info = device_info
        self._attr_translation_key = self.option_key

    @property
    def is_on(self) -> bool:
        """Return whether the option is enabled."""
        return self._entry.options.get(self.option_key, False)

    async def async_turn_on(self, **kwargs) -> None:
        """Enable the option."""
        await self._set_enabled(True)

    async def async_turn_off(self, **kwargs) -> None:
        """Disable the option."""
        await self._set_enabled(False)

    async def _set_enabled(self, enabled: bool) -> None:
        """Save the option and optionally reload the integration."""

        old_value = self.is_on
        self._log_option_change(old_value, enabled)

        self.sync_entities(self._entry.runtime_data, enabled)

        self.hass.config_entries.async_update_entry(
            self._entry,
            options={**self._entry.options, self.option_key: enabled},
        )
        self.async_write_ha_state()

        if self.reload_after_edit:
            await self.hass.config_entries.async_reload(self._entry.entry_id)
        else:
            await self.async_after_option_changed(enabled)

    async def async_after_option_changed(self, enabled: bool) -> None:
        """Handle option changes that do not require an integration reload."""

    @classmethod
    def sync_entities(cls, runtime_data: SolArkData, enabled: bool) -> None:
        """Sync entities affected by this option."""


class SolArkTimeOfUseEnabledSwitch(SolArkOptionSwitch):
    """Control whether Time of Use sensors are enabled."""

    option_key = CONF_OPTION_READ_TIME_OF_USE_REGISTERS

    @classmethod
    def sync_entities(cls, runtime_data: SolArkData, enabled: bool) -> None:
        """Enable or disable every Time of Use entity for this config entry."""
        entry = runtime_data.config_entry
        registry = async_get(runtime_data.hass)
        unique_ids = {f"{runtime_data.name}_{base_entry.key}" for base_entry in BaseEntryList.ENABLED_BY_DEFAULT_TOU}
        disabled_by = None if enabled else RegistryEntryDisabler.INTEGRATION

        for entity in registry.entities.values():
            if (
                entity.config_entry_id == entry.entry_id
                and entity.unique_id in unique_ids
                and entity.disabled_by in (None, RegistryEntryDisabler.INTEGRATION)
            ):
                registry.async_update_entity(
                    entity.entity_id,
                    disabled_by=disabled_by,
                )

    async def async_after_option_changed(self, enabled: bool) -> None:
        """Refresh Time of Use registers when enabled."""
        if enabled:
            await self._entry.runtime_data.coordinator.async_refresh_time_of_use_registers()

            add_sensor_entities(
                self._entry.runtime_data,
                {entry.key for entry in BaseEntryList.ENABLED_BY_DEFAULT_TOU},
            )


class SolArkRegisterWritesEnabledSwitch(SolArkOptionSwitch):
    """Control whether register writes are enabled."""

    option_key = CONF_OPTION_ENABLE_REGISTER_WRITES


class SolArkExtendedDataMetricsEnabledSwitch(SolArkOptionSwitch):
    """Control whether extended data metrics are enabled."""

    option_key = CONF_OPTION_ENABLE_EXTENDED_DATA_METRICS
