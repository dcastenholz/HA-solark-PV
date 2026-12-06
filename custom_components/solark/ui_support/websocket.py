"""WebSocket commands for the Sol-Ark user interface."""

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from ..const import DOMAIN


@websocket_api.websocket_command(
    {
        vol.Required("type"): "solark/get_options",
        vol.Required("entry_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_options(hass, connection, msg) -> None:
    """Return the saved options for a Sol-Ark config entry."""
    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to read integration options.")

    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        raise HomeAssistantError("Sol-Ark config entry was not found.")

    connection.send_result(msg["id"], dict(entry.options))


def register_commands(hass: HomeAssistant) -> None:
    """Register the Sol-Ark WebSocket commands."""
    websocket_api.async_register_command(hass, websocket_get_options)
