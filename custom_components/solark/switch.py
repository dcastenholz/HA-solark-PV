"""Configuration switches for Sol-Ark."""

from __future__ import annotations

from abc import abstractmethod
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import _LOGGER, HomeAssistant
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

    switches: list[SolArkOptionSwitch] = [
        SolArkTimeOfUseEnabledSwitch(entry, runtime_data.device_info),
        SolArkRegisterWritesEnabledSwitch(entry, runtime_data.device_info),
        SolArkExtendedDataMetricsEnabledSwitch(entry, runtime_data.device_info),
    ]

    for switch in switches:
        switch.sync_entities(switch.is_on)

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
        super().__init__(entry, device_info)

        self._attr_unique_id = f"{entry.entry_id}_{self.option_key}"
        self._attr_translation_key = self.option_key

    @property
    def is_on(self) -> bool:
        """Return whether the option is enabled."""
        return self._entry.options.get(self.option_key, False)

    async def async_after_option_changed(self, enabled: bool) -> None:
        """Override to handle option changed."""

    def sync_entities(self, enabled: bool) -> None:
        """Synchronize entities affected by this option."""

    def turn_on(self, **kwargs: Any) -> None:
        """Turn the entity on."""
        raise NotImplementedError

    async def async_turn_on(self, **kwargs) -> None:
        """Enable the option."""
        await self._set_enabled(True)

    def turn_off(self, **kwargs: Any) -> None:
        """Turn the entity off."""
        raise NotImplementedError

    async def async_turn_off(self, **kwargs) -> None:
        """Disable the option."""
        await self._set_enabled(False)

    async def _set_enabled(self, enabled: bool) -> None:
        """Save the option and optionally reload the integration."""

        old_value = self.is_on
        self._log_option_change(old_value, enabled)

        self.hass.config_entries.async_update_entry(
            self._entry,
            options={**self._entry.options, self.option_key: enabled},
        )

        if self.reload_after_edit:
            await self.hass.config_entries.async_reload(self._entry.entry_id)
        else:
            await self.async_after_option_changed(enabled)

        self.async_write_ha_state()


class SolArkTimeOfUseEnabledSwitch(SolArkOptionSwitch):
    """Control whether Time of Use sensors are enabled."""

    option_key = CONF_OPTION_READ_TIME_OF_USE_REGISTERS

    async def async_after_option_changed(self, enabled: bool) -> None:
        """Refresh Time of Use registers when enabled."""

        runtime_data = self.runtime_data

        self.sync_entities(enabled)

        if enabled:
            await runtime_data.coordinator.async_refresh_time_of_use_registers()

            add_sensor_entities(
                runtime_data,
                {entry.key for entry in BaseEntryList.TIME_OF_USE_REGISTER_COLLECTION},
            )

    def sync_entities(self, enabled: bool) -> None:
        """Enable or disable every Time of Use entity for this config entry."""

        _LOGGER.debug(
            "sync_entities called with enabled = %s",
            enabled,
        )

        self.runtime_data.entity_registry_helper.set_or_clear_entities_enabled(BaseEntryList.TIME_OF_USE_REGISTER_COLLECTION, enabled)


class SolArkRegisterWritesEnabledSwitch(SolArkOptionSwitch):
    """Control whether register writes are enabled."""

    option_key = CONF_OPTION_ENABLE_REGISTER_WRITES


class SolArkExtendedDataMetricsEnabledSwitch(SolArkOptionSwitch):
    """Control whether extended data metrics are enabled."""

    option_key = CONF_OPTION_ENABLE_EXTENDED_DATA_METRICS

    async def async_after_option_changed(self, enabled: bool) -> None:
        """Refresh Time of Use registers when enabled."""

        runtime_data = self.runtime_data

        self.sync_entities(enabled)

        if enabled:
            add_sensor_entities(
                runtime_data,
                {entry.key for entry in BaseEntryList.METRICS_SENSORS},
            )

    def sync_entities(self, enabled: bool) -> None:
        """Enable or disable every Data Metrics entity for this config entry."""

        self.runtime_data.entity_registry_helper.set_or_clear_entities_enabled(BaseEntryList.METRICS_SENSORS, enabled)
