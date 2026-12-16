"""Entity description helpers for SolArk."""

from dataclasses import replace

from homeassistant.helpers.entity import EntityDescription

from ..map.entry.map_entry import MapEntry
from ..maps.map_entry_groups import MapEntryGroups


class EntityDescriptionHelper:
    """Helpers for updating entity description defaults."""

    @staticmethod
    def set_entity_registry_enabled_default(entity_description: EntityDescription, enabled: bool) -> None:
        """Return an entity description with updated default enablement."""
        replace(entity_description, entity_registry_enabled_default=enabled)

    @staticmethod
    def _set_entity_registry_enabled_default(entries: list[MapEntry], enabled: bool) -> None:
        """Sets a list of entries to be enabled or disabled by default.

        This only affects the entries on first setup of the integration.
        """

        for entry in entries:
            entry.entity_description = replace(entry.entity_description, entity_registry_enabled_default=enabled)

    @staticmethod
    def set_entity_registry_enabled_defaults() -> None:
        """Set default enabled entities based on the user's options."""
        EntityDescriptionHelper._set_entity_registry_enabled_default(MapEntryGroups.ENABLED_BY_DEFAULT_INVERTER_DATA, True)
        EntityDescriptionHelper._set_entity_registry_enabled_default(MapEntryGroups.ENABLED_BY_DEFAULT_CLASSIC, True)
        EntityDescriptionHelper._set_entity_registry_enabled_default(MapEntryGroups.ENABLED_BY_DEFAULT_CLASSIC_NON_REGISTERS, True)
        EntityDescriptionHelper._set_entity_registry_enabled_default(MapEntryGroups.ENABLED_BY_DEFAULT_NEW, True)
