"""Shared functionality for Sol-Ark configuration entities."""

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityCategory

from ..data import SolArkData

_LOGGER = logging.getLogger(__name__)


class SolArkOptionEntityMixin:
    """Mixin for logging Sol-Ark configuration option changes."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_entity_registry_enabled_default = True

    _entry: ConfigEntry
    option_key: str

    def __init__(self, entry: ConfigEntry, device_info: DeviceInfo) -> None:
        """Initialize the option entity for a config entry."""
        self._entry = entry
        self._attr_device_info = device_info

    @property
    def runtime_data(self) -> SolArkData:
        """Return the runtime_data from the config entry."""
        return self._entry.runtime_data

    def _log_option_change(self, old_value: Any, new_value: Any) -> None:
        """Log a configuration option change."""
        if old_value == new_value:
            return

        _LOGGER.debug(
            "Option changed: %s (%s): %s => %s",
            self.option_key,
            self._entry.title,
            old_value,
            new_value,
        )
