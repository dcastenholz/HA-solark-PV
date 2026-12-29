"""WebSocket commands for the Sol-Ark panel."""

import probatio

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from ...config.config_schema import OPTION_DEFINITIONS
from ...const import DOMAIN
from ...data import SolArkData
from .options import get_options_response, validate_admin


def _get_option_entity_ids(
    hass: HomeAssistant,
    entry: ConfigEntry[SolArkData],
) -> dict[str, str | None]:
    """Return the entity IDs for the Sol-Ark option entities."""
    registry = er.async_get(hass)
    entities = er.async_entries_for_config_entry(registry, entry.entry_id)

    return {
        definition["key"]: next(
            (
                entity.entity_id
                for entity in entities
                if entity.platform == DOMAIN
                and entity.unique_id == f"{entry.runtime_data.name}_{definition['key']}"
                and entity.entity_id.startswith(f"{'number' if definition['type'] == 'number' else 'switch'}.")
            ),
            None,
        )
        for definition in OPTION_DEFINITIONS
    }


def _get_panel_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[SolArkData],
) -> dict[str, object]:
    """Return the panel initialization data for a config entry."""
    return {
        "entry_id": entry.entry_id,
        "domain": entry.domain,
        "title": entry.title,
        **get_options_response(entry),
        "optionEntityIds": _get_option_entity_ids(hass, entry),
    }


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/get_panel_entry",
    }
)
@websocket_api.async_response
async def websocket_get_panel_entry(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, object],
) -> None:
    """Return all Sol-Ark configuration entries and their panel data."""
    validate_admin(connection)

    entries: list[ConfigEntry[SolArkData]] = hass.config_entries.async_entries(DOMAIN)

    msg_id = msg["id"]
    assert isinstance(msg_id, int)

    connection.send_result(
        msg_id,
        {
            "entries": [_get_panel_entry(hass, entry) for entry in entries],
        },
    )


def register_commands(hass: HomeAssistant) -> None:
    """Register the Sol-Ark panel WebSocket commands."""
    websocket_api.async_register_command(hass, websocket_get_panel_entry)
