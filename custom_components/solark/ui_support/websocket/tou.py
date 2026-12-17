"""WebSocket commands for Sol-Ark Time of Use settings."""

import probatio

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from ...const import DOMAIN
from ...data import SolArkData
from ..tou import TimeOfUse, TimeOfUseValues


def _get_tou(hass: HomeAssistant, entry_id: str) -> TimeOfUse:
    """Return the Time of Use instance for a config entry."""

    entry = hass.config_entries.async_get_entry(entry_id)

    if entry is None or entry.domain != DOMAIN:
        raise HomeAssistantError("Sol-Ark config entry was not found.")

    runtime_data: SolArkData = entry.runtime_data

    tou: TimeOfUse | None = runtime_data.tou if runtime_data is not None else None

    if tou is None:
        raise HomeAssistantError("Time of Use support is not initialized.")

    return tou


def _serialize_values(values: TimeOfUseValues) -> dict:
    """Serialize Time of Use values for the frontend."""

    return {
        "enabled": values.enabled,
        "battery_measurement_mode": values.battery_measurement_mode,
        "periods": [
            {
                "period": period_number,
                "time": period.time,
                "power": period.power,
                "voltage": period.voltage,
                "soc": period.soc,
                "charge_sell": period.charge_sell,
            }
            for period_number, period in enumerate(values.periods, start=1)
        ],
    }


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/get_tou",
        probatio.Required("entry_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_tou(hass, connection, msg) -> None:
    """Return current and draft TOU settings."""

    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to read TOU settings.")

    tou: TimeOfUse = _get_tou(hass, msg["entry_id"])

    connection.send_result(
        msg["id"],
        {
            "periods": _serialize_values(tou.current)["periods"],
            "enabled": tou.current.enabled,
            "battery_measurement_mode": (tou.current.battery_measurement_mode),
            "current": _serialize_values(tou.current),
            "draft": _serialize_values(tou.draft),
            "is_dirty": tou.is_dirty,
            "is_saving": tou.is_saving,
        },
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/set_tou",
        probatio.Required("entry_id"): str,
        probatio.Required("periods"): list,
    }
)
@websocket_api.async_response
async def websocket_set_tou(hass, connection, msg) -> None:
    """Update the TOU draft configuration."""

    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to change TOU settings.")

    tou: TimeOfUse = _get_tou(hass, msg["entry_id"])

    allowed_fields = {
        "id",
        "type",
        "entry_id",
        "periods",
        "enabled",
        "battery_measurement_mode",
    }

    if set(msg) - allowed_fields:
        raise HomeAssistantError("Unexpected fields in TOU update.")

    try:
        tou.update_draft_from_message(
            {
                key: msg[key]
                for key in (
                    "periods",
                    "enabled",
                    "battery_measurement_mode",
                )
                if key in msg
            }
        )
    except ValueError as err:
        raise HomeAssistantError(str(err)) from err

    connection.send_result(
        msg["id"],
        {
            "draft": _serialize_values(tou.draft),
            "is_dirty": tou.is_dirty,
        },
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/reset_tou",
        probatio.Required("entry_id"): str,
    }
)
@websocket_api.async_response
async def websocket_reset_tou(hass, connection, msg) -> None:
    """Discard TOU draft changes."""

    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to change TOU settings.")

    tou: TimeOfUse = _get_tou(hass, msg["entry_id"])

    tou.reset_draft()

    connection.send_result(
        msg["id"],
        {
            "current": _serialize_values(tou.current),
            "draft": _serialize_values(tou.draft),
            "is_dirty": tou.is_dirty,
        },
    )


def register_commands(hass: HomeAssistant) -> None:
    """Register the TOU WebSocket commands."""

    websocket_api.async_register_command(hass, websocket_get_tou)
    websocket_api.async_register_command(hass, websocket_set_tou)
    websocket_api.async_register_command(hass, websocket_reset_tou)
