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
        probatio.Required("type"): "solark/get_tou_diagnostics",
        probatio.Required("entry_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_tou_diagnostics(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, object],
) -> None:
    """Return the current Time of Use settings for diagnostics."""

    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to read TOU diagnostics.")

    entry = hass.config_entries.async_get_entry(msg["entry_id"])

    if entry is None or entry.domain != DOMAIN:
        raise HomeAssistantError("Sol-Ark config entry was not found.")

    runtime_data: SolArkData = entry.runtime_data

    try:
        tou = TimeOfUse.from_register_map(runtime_data)
    except (TypeError, ValueError) as err:
        raise HomeAssistantError(f"Unable to read Time of Use settings: {err}") from err

    connection.send_result(
        msg["id"],
        tou.serialize(),
    )


def register_commands(hass: HomeAssistant) -> None:
    """Register the Time of Use diagnostics WebSocket command."""

    websocket_api.async_register_command(hass, websocket_get_tou_diagnostics)
