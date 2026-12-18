"""WebSocket commands for the Sol-Ark user interface."""

import probatio

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from ...config.config_schema import OPTION_DEFINITIONS
from ...const import DOMAIN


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
    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to read integration options.")

    entry = hass.config_entries.async_get_entry(str(msg["entry_id"]))

    if entry is None or entry.domain != DOMAIN:
        raise HomeAssistantError("Sol-Ark config entry was not found.")

    options = {definition["key"]: entry.options.get(definition["key"], definition["default"]) for definition in OPTION_DEFINITIONS}

    msg_id = msg["id"]
    assert isinstance(msg_id, int)
    connection.send_result(
        msg_id,
        {
            "options": options,
            "definitions": [dict(definition) for definition in OPTION_DEFINITIONS],
        },
    )


def register_commands(hass: HomeAssistant) -> None:
    """Register the Sol-Ark WebSocket commands."""
    websocket_api.async_register_command(hass, websocket_get_options)
