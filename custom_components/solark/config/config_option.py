"""Shared functionality for Sol-Ark configuration entities."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo

from ..data import SolArkData
from ..entry_map.sensor_entry import ConfigEntry

_LOGGER = logging.getLogger(__name__)


class SolArkOptionEntityMixin:
    """Mixin for logging Sol-Ark configuration option changes."""

    _entry: ConfigEntry
    option_key: str

    def __init__(self, entry: ConfigEntry, device_info: DeviceInfo) -> None:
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
            "Option changed: %s (%s): %s -> %s",
            self.option_key,
            self._entry.title,
            old_value,
            new_value,
        )
