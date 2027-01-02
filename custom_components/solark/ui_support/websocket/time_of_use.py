"""WebSocket commands for Sol-Ark Time of Use diagnostics."""

import probatio

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from ...data import SolArkData
from ..time_of_use.time_of_use import TimeOfUse
from ..time_of_use.time_of_use_storage import TimeOfUseStorage


def _get_runtime_data(hass: HomeAssistant, msg: dict[str, object]) -> SolArkData:
    """Get the runtime_data from the coordinator for a config entry."""

    msg_id = msg["id"]
    assert isinstance(msg_id, int)

    entry_id: str = require_entry_id(msg)

    entry = hass.config_entries.async_get_entry(entry_id)

    if entry is None:
        raise HomeAssistantError(f"Config entry '{entry_id}' was not found.")

    if not isinstance(entry.runtime_data, SolArkData):
        raise HomeAssistantError("Invalid runtime_data.")

    return entry.runtime_data


def require_entry_id(msg: dict[str, object]) -> str:
    """Return the config entry ID from a WebSocket message."""
    entry_id = msg["entry_id"]

    if not isinstance(entry_id, str):
        raise HomeAssistantError("Invalid config entry ID.")

    return entry_id


def require_name(msg: dict[str, object]) -> str:
    """Return a validated saved configuration name."""
    name = msg["name"]

    if not isinstance(name, str):
        raise HomeAssistantError("Invalid configuration name.")

    name = name.strip()

    if not name:
        raise HomeAssistantError("Configuration name cannot be empty.")

    if len(name) > 64:
        raise HomeAssistantError("Configuration name cannot exceed 64 characters.")

    return name


def require_description(msg: dict[str, object]) -> str:
    """Return the saved configuration description."""
    description = msg["description"]

    if not isinstance(description, str):
        raise HomeAssistantError("Configuration description must be a string.")

    return description.strip()


def require_time_of_use_data(msg: dict[str, object]) -> dict[str, object]:
    """Return the Time of Use payload from a WebSocket message."""
    data = msg["time_of_use"]

    if not isinstance(data, dict):
        raise HomeAssistantError("Invalid Time of Use data.")

    return data


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/get_current_time_of_use",
        probatio.Required("entry_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_current_time_of_use(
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
        runtime_data = _get_runtime_data(hass, msg)
        time_of_use = TimeOfUse.from_register_map(runtime_data)

        connection.send_result(msg_id, time_of_use.serialize())

    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"Unable to read Time of Use settings: {err}") from err


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/save_time_of_use",
        probatio.Required("entry_id"): str,
        probatio.Required("time_of_use"): dict,
    }
)
@websocket_api.async_response
async def websocket_save_time_of_use(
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
        runtime_data = _get_runtime_data(hass, msg)
        time_of_use = TimeOfUse.deserialize(runtime_data, require_time_of_use_data(msg))

        await time_of_use.write_to_registers(runtime_data)

        connection.send_result(msg_id)

    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"Unable to update Time of Use settings: {err}") from err


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/list_time_of_use",
        probatio.Required("entry_id"): str,
    }
)
@websocket_api.async_response
async def websocket_list_time_of_use(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, object],
) -> None:
    """Return the names and descriptions of saved configurations."""
    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to read saved configurations.")

    msg_id = msg["id"]
    assert isinstance(msg_id, int)

    try:
        storage = TimeOfUseStorage(hass, require_entry_id(msg))

        connection.send_result(msg_id, await storage.async_list())

    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"Unable to list saved Time of Use configurations: {err}") from err


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/store_time_of_use",
        probatio.Required("entry_id"): str,
        probatio.Required("name"): str,
        probatio.Required("description"): str,
        probatio.Required("time_of_use"): dict,
    }
)
@websocket_api.async_response
async def websocket_store_time_of_use(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, object],
) -> None:
    """Save a named Time of Use configuration."""
    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to save configurations.")

    msg_id = msg["id"]
    assert isinstance(msg_id, int)

    try:
        runtime_data = _get_runtime_data(hass, msg)
        storage = TimeOfUseStorage(hass, require_entry_id(msg))
        name = require_name(msg)
        description = require_description(msg)
        time_of_use = TimeOfUse.deserialize(runtime_data, require_time_of_use_data(msg))

        await storage.async_store(name, description, time_of_use)

        connection.send_result(msg_id)

    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"Unable to save Time of Use configuration: {err}") from err


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/load_time_of_use",
        probatio.Required("entry_id"): str,
        probatio.Required("name"): str,
    }
)
@websocket_api.async_response
async def websocket_load_time_of_use(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, object],
) -> None:
    """Load a named Time of Use configuration."""
    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to load configurations.")

    msg_id = msg["id"]
    assert isinstance(msg_id, int)

    try:
        runtime_data = _get_runtime_data(hass, msg)
        storage = TimeOfUseStorage(hass, require_entry_id(msg))
        name = require_name(msg)

        time_of_use = await storage.async_load(runtime_data, name)

        connection.send_result(msg_id, time_of_use.serialize())

    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"Unable to load Time of Use configuration: {err}") from err


def register_commands(hass: HomeAssistant) -> None:
    """Register the Time of Use WebSocket commands."""
    websocket_api.async_register_command(hass, websocket_get_current_time_of_use)
    websocket_api.async_register_command(hass, websocket_save_time_of_use)
    websocket_api.async_register_command(hass, websocket_list_time_of_use)
    websocket_api.async_register_command(hass, websocket_store_time_of_use)
    websocket_api.async_register_command(hass, websocket_load_time_of_use)
