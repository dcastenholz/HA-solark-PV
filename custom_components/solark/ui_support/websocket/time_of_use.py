"""WebSocket commands for Sol-Ark Time of Use diagnostics."""

import asyncio

import probatio

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

from ...coordinator.coordinator import SolArkCoordinator
from ..time_of_use.time_of_use import TimeOfUse

_STORAGE_VERSION = 1
_STORAGE_LOCKS: dict[str, asyncio.Lock] = {}


def get_coordinator(
    hass: HomeAssistant,
    entry_id: str,
) -> SolArkCoordinator:
    """Get the coordinator for a config entry."""
    entry = hass.config_entries.async_get_entry(entry_id)

    if entry is None:
        raise HomeAssistantError(f"Config entry '{entry_id}' was not found.")

    return entry.runtime_data.coordinator


def get_storage(
    hass: HomeAssistant,
    entry_id: str,
) -> Store[dict[str, object]]:
    """Get the persistent Time of Use configuration store."""
    return Store(
        hass,
        _STORAGE_VERSION,
        f"solark.time_of_use.{entry_id}",
    )


def get_storage_lock(entry_id: str) -> asyncio.Lock:
    """Get the lock for a config entry's storage."""
    if entry_id not in _STORAGE_LOCKS:
        _STORAGE_LOCKS[entry_id] = asyncio.Lock()

    return _STORAGE_LOCKS[entry_id]


async def load_configurations(
    hass: HomeAssistant,
    entry_id: str,
) -> dict[str, dict[str, object]]:
    """Load saved Time of Use configurations."""
    data = await get_storage(hass, entry_id).async_load()

    if data is None:
        return {}

    configurations = data.get("configurations")

    if not isinstance(configurations, dict):
        raise HomeAssistantError("Invalid saved Time of Use configuration data.")

    return {
        name: configuration for name, configuration in configurations.items() if isinstance(name, str) and isinstance(configuration, dict)
    }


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


def require_configuration(
    configuration: dict[str, object],
) -> tuple[str, dict[str, object]]:
    """Return the description and Time of Use data from a saved configuration."""
    description = configuration.get("description")
    time_of_use = configuration.get("time_of_use")

    if not isinstance(description, str):
        raise HomeAssistantError("Invalid saved configuration description.")

    if not isinstance(time_of_use, dict):
        raise HomeAssistantError("Invalid saved Time of Use configuration.")

    return description, time_of_use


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
        entry_id = require_entry_id(msg)
        configurations = await load_configurations(hass, entry_id)

        saved_configurations = {name: require_configuration(configuration)[0] for name, configuration in configurations.items()}

        connection.send_result(
            msg_id,
            {
                "names": sorted(saved_configurations),
                "descriptions": saved_configurations,
            },
        )

    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"Unable to list saved Time of Use configurations: {err}") from err


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/save_time_of_use",
        probatio.Required("entry_id"): str,
        probatio.Required("name"): str,
        probatio.Required("description"): str,
        probatio.Required("time_of_use"): dict,
    }
)
@websocket_api.async_response
async def websocket_save_time_of_use(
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
        entry_id = require_entry_id(msg)
        name = require_name(msg)
        description = require_description(msg)

        time_of_use = TimeOfUse.deserialize(require_time_of_use_data(msg))

        configuration = {
            "description": description,
            "time_of_use": time_of_use.serialize(),
        }

        async with get_storage_lock(entry_id):
            configurations = await load_configurations(hass, entry_id)
            configurations[name] = configuration

            await get_storage(hass, entry_id).async_save({"configurations": configurations})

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
        entry_id = require_entry_id(msg)
        name = require_name(msg)

        configurations = await load_configurations(hass, entry_id)
        configuration = configurations.get(name)

        if configuration is None:
            raise HomeAssistantError(f"Saved configuration '{name}' was not found.")

        _, time_of_use_data = require_configuration(configuration)
        time_of_use = TimeOfUse.deserialize(time_of_use_data)

        connection.send_result(msg_id, time_of_use.serialize())

    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"Unable to load Time of Use configuration: {err}") from err


def register_commands(hass: HomeAssistant) -> None:
    """Register the Time of Use WebSocket commands."""
    websocket_api.async_register_command(hass, websocket_get_time_of_use)
    websocket_api.async_register_command(hass, websocket_set_time_of_use)
    websocket_api.async_register_command(hass, websocket_list_time_of_use)
    websocket_api.async_register_command(hass, websocket_save_time_of_use)
    websocket_api.async_register_command(hass, websocket_load_time_of_use)
