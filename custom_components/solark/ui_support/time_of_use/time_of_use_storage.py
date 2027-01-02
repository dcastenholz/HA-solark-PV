"""Persistent storage for Sol-Ark Time of Use configurations."""

import asyncio

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

from ...const import DOMAIN
from ...data import SolArkData
from ..time_of_use.time_of_use import TimeOfUse

_STORAGE_VERSION = 1
_STORAGE_LOCKS: dict[str, asyncio.Lock] = {}


class TimeOfUseStorage:
    """Manage persistent storage of named Time of Use configurations."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
    ) -> None:
        """Initialize the Time of Use storage."""
        self._entry_id = entry_id
        self._store: Store[dict[str, object]] = Store(
            hass,
            _STORAGE_VERSION,
            f"{DOMAIN}.time_of_use.{entry_id}",
        )

    @property
    def _lock(self) -> asyncio.Lock:
        """Return the lock for this config entry's storage."""
        if self._entry_id not in _STORAGE_LOCKS:
            _STORAGE_LOCKS[self._entry_id] = asyncio.Lock()

        return _STORAGE_LOCKS[self._entry_id]

    async def _load_configurations(self) -> dict[str, dict[str, object]]:
        """Load saved configurations from persistent storage."""
        data = await self._store.async_load()

        if data is None:
            return {}

        configurations = data.get("configurations")

        if not isinstance(configurations, dict):
            raise HomeAssistantError("Invalid saved Time of Use configuration data.")

        return {
            name: configuration
            for name, configuration in configurations.items()
            if isinstance(name, str) and isinstance(configuration, dict)
        }

    @staticmethod
    def _require_configuration(
        configuration: dict[str, object],
    ) -> tuple[str, dict[str, object]]:
        """Validate and return a saved configuration."""
        description = configuration.get("description")
        time_of_use = configuration.get("time_of_use")

        if not isinstance(description, str):
            raise HomeAssistantError("Invalid saved configuration description.")

        if not isinstance(time_of_use, dict):
            raise HomeAssistantError("Invalid saved Time of Use configuration.")

        return description, time_of_use

    async def async_list(self) -> dict[str, object]:
        """Return the names and descriptions of saved configurations."""
        configurations = await self._load_configurations()

        descriptions = {name: self._require_configuration(configuration)[0] for name, configuration in configurations.items()}

        return {
            "names": sorted(descriptions),
            "descriptions": descriptions,
        }

    async def async_store(
        self,
        name: str,
        description: str,
        time_of_use: TimeOfUse,
    ) -> None:
        """Save a named Time of Use configuration."""
        configuration = {
            "description": description,
            "time_of_use": time_of_use.serialize(),
        }

        async with self._lock:
            configurations = await self._load_configurations()
            configurations[name] = configuration

            await self._store.async_save({"configurations": configurations})

    async def async_load(self, runtime_data: SolArkData, name: str) -> TimeOfUse:
        """Load a named Time of Use configuration."""
        configurations = await self._load_configurations()
        configuration = configurations.get(name)

        if configuration is None:
            raise HomeAssistantError(f"Saved configuration '{name}' was not found.")

        _, time_of_use_data = self._require_configuration(configuration)

        return TimeOfUse.deserialize(runtime_data, time_of_use_data)
