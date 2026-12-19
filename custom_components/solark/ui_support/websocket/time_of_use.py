"""WebSocket commands for Sol-Ark Time of Use diagnostics."""

import probatio

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from ...coordinator.coordinator import SolArkCoordinator
from ..time_of_use.time_of_use import TimeOfUse


def get_coordinator(
    hass: HomeAssistant,
    entry_id: str,
) -> SolArkCoordinator:
    """Get the coordinator for a config entry."""
    entry = hass.config_entries.async_get_entry(entry_id)

    if entry is None:
        raise HomeAssistantError(f"Config entry '{entry_id}' was not found.")

    return entry.runtime_data.coordinator


def require_entry_id(msg: dict[str, object]) -> str:
    """Return the config entry ID from a WebSocket message."""
    entry_id = msg["entry_id"]

    if not isinstance(entry_id, str):
        raise HomeAssistantError("Invalid config entry ID.")

    return entry_id


def require_time_of_use_data(msg: dict[str, object]) -> dict[str, object]:
    """Return the Time of Use payload from a WebSocket message."""
    data = msg["time_of_use"]

    if not isinstance(data, dict):
        raise HomeAssistantError("Invalid Time of Use data.")

    return data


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
        raise HomeAssistantError("Administrator access is required to read Time of Use data.")

    msg_id = msg["id"]
    assert isinstance(msg_id, int)

    try:
        time_of_use = TimeOfUse.from_register_map()
        connection.send_result(msg_id, time_of_use.serialize())

    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"Unable to read Time of Use settings: {err}") from err


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/set_time_of_use",
        probatio.Required("entry_id"): str,
        probatio.Required("time_of_use"): dict,
    }
)
@websocket_api.async_response
async def websocket_set_time_of_use(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, object],
) -> None:
    """Update the Time of Use configuration."""

    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to change Time of Use settings.")

    msg_id = msg["id"]
    assert isinstance(msg_id, int)

    try:
        coordinator = get_coordinator(hass, require_entry_id(msg))
        time_of_use = TimeOfUse.deserialize(require_time_of_use_data(msg))

        await time_of_use.write_registers(coordinator)

        connection.send_result(msg_id)

    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"Unable to update Time of Use settings: {err}") from err


def register_commands(hass: HomeAssistant) -> None:
    """Register the Time of Use diagnostics WebSocket commands."""
    websocket_api.async_register_command(hass, websocket_get_time_of_use)
    websocket_api.async_register_command(hass, websocket_set_time_of_use)
