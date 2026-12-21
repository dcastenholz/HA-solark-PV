"""Persistent storage for named Time of Use schedules."""

import asyncio
from typing import TYPE_CHECKING, Any, TypedDict

from homeassistant.helpers.storage import Store

from ...const import DOMAIN

if TYPE_CHECKING:
    from ...data import SolArkData
    from .time_of_use import TimeOfUse


STORAGE_VERSION = 1
STORAGE_KEY = f"{DOMAIN}.time_of_use"


class StoredTimeOfUseSchedule(TypedDict):
    """Stored named Time of Use schedule."""

    description: str
    time_of_use: dict[str, Any]


class TimeOfUseStorage:
    """Persist multiple named Time of Use schedules per config entry."""

    def __init__(self, runtime_data: SolArkData) -> None:
        """Initialize storage for the config entry."""
        self.runtime_data = runtime_data

        self._store = Store(
            runtime_data.hass,
            STORAGE_VERSION,
            f"{STORAGE_KEY}.{runtime_data.config_entry.entry_id}",
        )

        self._schedules: dict[str, StoredTimeOfUseSchedule] = {}
        self._loaded = False
        self._lock = asyncio.Lock()

    async def _async_load_storage(self) -> None:
        """Load stored schedules once."""
        if self._loaded:
            return

        stored = await self._store.async_load()

        if isinstance(stored, dict):
            self._schedules = stored

        self._loaded = True

    async def _async_save_storage(self) -> None:
        """Persist all named schedules."""
        await self._store.async_save(self._schedules)

    async def async_save(
        self,
        name: str,
        time_of_use: TimeOfUse,
        description: str = "",
    ) -> None:
        """Save a Time of Use schedule using the supplied name and description."""
        name = name.strip()

        if not name:
            raise ValueError("Time of Use schedule name cannot be empty.")

        async with self._lock:
            await self._async_load_storage()

            self._schedules[name] = {
                "description": description.strip(),
                "time_of_use": time_of_use.serialize(),
            }

            await self._async_save_storage()

    async def async_load(self, name: str) -> TimeOfUse | None:
        """Load a named Time of Use schedule."""
        async with self._lock:
            await self._async_load_storage()

            stored = self._schedules.get(name)

            if stored is None:
                return None

            return TimeOfUse.deserialize(stored["time_of_use"])

    async def async_list(self) -> list[str]:
        """Return the names of all saved schedules."""
        async with self._lock:
            await self._async_load_storage()

            return sorted(self._schedules)

    async def async_delete(self, name: str) -> bool:
        """Delete a named schedule. Return whether it existed."""
        async with self._lock:
            await self._async_load_storage()

            if name not in self._schedules:
                return False

            del self._schedules[name]

            await self._async_save_storage()

            return True

    async def async_get_description(self, name: str) -> str | None:
        """Return the description of a named schedule."""
        async with self._lock:
            await self._async_load_storage()

            stored = self._schedules.get(name)

            if stored is None:
                return None

            return stored["description"]
