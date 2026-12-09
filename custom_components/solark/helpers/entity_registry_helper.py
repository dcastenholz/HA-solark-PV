"""Helpers for managing Sol-Ark entity registry entries."""

from typing import TYPE_CHECKING

# from homeassistant.helpers import entity_registry as er
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import _LOGGER, HomeAssistant
from homeassistant.helpers.entity_registry import RegistryEntryDisabler, async_get

from ..map.entry.base_entry import BaseMapEntry
from ..map.entry.base_register_map_entry import BaseRegisterMapEntry
from ..maps.solark_register_map import SolArkRegisterMap

if TYPE_CHECKING:
    from ..data import SolArkData


class EntityRegistryHelper:
    """Entity registery helper methods."""

    runtime_data: SolArkData
    entry: ConfigEntry

    def __init__(self, runtime_data: SolArkData):
        """Initialize the helper with Sol-Ark runtime data."""
        self.runtime_data = runtime_data
        self.entry = runtime_data.config_entry

    @staticmethod
    # TODO - Fix this logic. enabled_register_entries does not currently filter anything out.
    def enabled_register_entries(hass: HomeAssistant, config_entry: ConfigEntry) -> list[BaseRegisterMapEntry]:
        """Build the runtime register entries for enabled entities."""

        return [entry for entry in SolArkRegisterMap.ALL_REGISTER_ENTRIES]

        # entity_registry = er.async_get(hass)

        # entities = er.async_entries_for_config_entry(
        #     entity_registry,
        #     config_entry.entry_id,
        # )

        # enabled_unique_ids = {entity.unique_id for entity in entities if entity.disabled_by is None}

        # return [entry for entry in SolArkRegisterMap.ALL_REGISTER_ENTRIES if entry.unique_id(config_entry.title) in enabled_unique_ids]

    def set_or_clear_entities_enabled(self, register_collection: list[BaseMapEntry], enabled: bool) -> None:
        """Enable or disable registered entities for this config entry."""

        _LOGGER.debug(
            "set_or_clear_entities_enabled called with enabled = %s",
            enabled,
        )

        registry = async_get(self.runtime_data.hass)
        unique_ids = {f"{self.runtime_data.name}_{base_entry.key}" for base_entry in register_collection}
        disabled_by = None if enabled else RegistryEntryDisabler.INTEGRATION

        for entity in registry.entities.values():
            if (
                entity.config_entry_id == self.entry.entry_id
                and entity.unique_id in unique_ids
                and entity.disabled_by in (None, RegistryEntryDisabler.INTEGRATION)
            ):
                updated = registry.async_update_entity(
                    entity.entity_id,
                    disabled_by=disabled_by,
                )

                _LOGGER.debug(
                    "Updated entity %s unique_id=%s disabled_by: %s => %s",
                    entity.entity_id,
                    entity.unique_id,
                    entity.disabled_by,
                    updated,
                )
