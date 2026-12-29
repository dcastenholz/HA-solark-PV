"""WebSocket commands for Sol-Ark integration options."""

import probatio

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from ...config.config_schema import OPTION_DEFINITIONS
from ...const import DOMAIN
from ...data import SolArkData


def validate_admin(connection: websocket_api.ActiveConnection) -> None:
    """Require administrator access."""
    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to read integration options.")


def get_config_entry(
    hass: HomeAssistant,
    entry_id: str,
) -> ConfigEntry[SolArkData]:
    """Return a Sol-Ark config entry."""
    entry: ConfigEntry[SolArkData] | None = hass.config_entries.async_get_entry(entry_id)

    if entry is None or entry.domain != DOMAIN:
        raise HomeAssistantError("Sol-Ark config entry was not found.")

    return entry


def get_options(entry: ConfigEntry[SolArkData]) -> dict[str, object]:
    """Return the saved options with defaults applied."""
    return {definition["key"]: entry.options.get(definition["key"], definition["default"]) for definition in OPTION_DEFINITIONS}


def get_options_response(entry: ConfigEntry[SolArkData]) -> dict[str, object]:
    """Return the options and their definitions."""
    return {
        "options": get_options(entry),
        "definitions": [dict(definition) for definition in OPTION_DEFINITIONS],
    }


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/get_options",
        probatio.Required("entry_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_options(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, object],
) -> None:
    """Return the saved options for a Sol-Ark config entry."""
    validate_admin(connection)
    entry = get_config_entry(hass, str(msg["entry_id"]))

    msg_id = msg["id"]
    assert isinstance(msg_id, int)

    connection.send_result(msg_id, get_options_response(entry))


def register_commands(hass: HomeAssistant) -> None:
    """Register the Sol-Ark WebSocket commands."""
    websocket_api.async_register_command(hass, websocket_get_options)
