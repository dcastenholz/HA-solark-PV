"""WebSocket commands for Sol-Ark Time of Use diagnostics."""

import probatio

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from ...const import DOMAIN
from ...data import SolArkData
from ..time_of_use.time_of_use import TimeOfUse


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/get_time_of_use",
        probatio.Required("entry_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_time_of_use(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, object],
) -> None:
    """Return the current Time of Use settings."""

    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to read time of use data.")

    entry = hass.config_entries.async_get_entry(str(msg["entry_id"]))

    if entry is None or entry.domain != DOMAIN:
        raise HomeAssistantError("Sol-Ark config entry was not found.")

    runtime_data: SolArkData = entry.runtime_data

    try:
        time_of_use = TimeOfUse.from_register_map(runtime_data)
    except (TypeError, ValueError) as err:
        raise HomeAssistantError(f"Unable to read Time of Use settings: {err}") from err

    msg_id = msg["id"]
    assert isinstance(msg_id, int)
    connection.send_result(msg_id, time_of_use.serialize())


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/set_time_of_use",
        probatio.Required("entry_id"): str,
        probatio.Required("periods"): list,
    }
)
@websocket_api.async_response
async def websocket_set_time_of_use(hass, connection, msg) -> None:
    """Update the Time of Use draft configuration."""

    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to change time of use settings.")


def register_commands(hass: HomeAssistant) -> None:
    """Register the Time of Use diagnostics WebSocket commands."""
    websocket_api.async_register_command(hass, websocket_get_time_of_use)
    websocket_api.async_register_command(hass, websocket_set_time_of_use)
