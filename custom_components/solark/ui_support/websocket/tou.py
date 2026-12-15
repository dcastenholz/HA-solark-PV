"""WebSocket commands for Sol-Ark Time of Use settings."""

import math

import probatio

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from ...const import DOMAIN

TOU_PERIODS = 6

TOU_FIELDS = {
    "time",
    "power",
    "voltage",
    "soc",
    "charge_sell",
}


def _get_tou(hass: HomeAssistant, entry_id: str):
    """Return the Time of Use instance for a config entry."""

    entry = hass.config_entries.async_get_entry(entry_id)

    if entry is None or entry.domain != DOMAIN:
        raise HomeAssistantError("Sol-Ark config entry was not found.")

    tou = getattr(entry.runtime_data, "tou", None)

    if tou is None:
        raise HomeAssistantError("Time of Use support is not initialized.")

    return tou


def _serialize_values(values) -> dict:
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


def _validate_periods(periods: list) -> list[dict]:
    """Validate submitted TOU periods."""

    if len(periods) != TOU_PERIODS:
        raise HomeAssistantError("Exactly six TOU periods must be submitted.")

    validated_periods = []

    for expected_period, period in enumerate(periods, start=1):
        if not isinstance(period, dict):
            raise HomeAssistantError("Invalid TOU period.")

        if period.get("period") != expected_period:
            raise HomeAssistantError("TOU periods must be submitted in order from 1 to 6.")

        if set(period) != TOU_FIELDS | {"period"}:
            raise HomeAssistantError(f"Invalid fields in TOU period {expected_period}.")

        time = period["time"]
        power = period["power"]
        voltage = period["voltage"]
        soc = period["soc"]
        charge_sell = period["charge_sell"]

        if not isinstance(time, int) or isinstance(time, bool) or not 0 <= time <= 2359 or time % 100 >= 60 or time // 100 > 23:
            raise HomeAssistantError(f"Invalid starting time in TOU period {expected_period}.")

        if not isinstance(power, (int, float)) or isinstance(power, bool) or not math.isfinite(power) or not 0 <= power <= 65535:
            raise HomeAssistantError(f"Invalid power in TOU period {expected_period}.")

        if not isinstance(voltage, (int, float)) or isinstance(voltage, bool) or not math.isfinite(voltage) or not 0 <= voltage <= 6553.5:
            raise HomeAssistantError(f"Invalid voltage in TOU period {expected_period}.")

        if not isinstance(soc, (int, float)) or isinstance(soc, bool) or not math.isfinite(soc) or not 0 <= soc <= 100:
            raise HomeAssistantError(f"Invalid SOC in TOU period {expected_period}.")

        if not isinstance(charge_sell, int) or isinstance(charge_sell, bool) or charge_sell not in (0, 1, 2, 3):
            raise HomeAssistantError(f"Invalid Charge/Sell setting in TOU period {expected_period}.")

        validated_periods.append(
            {
                "period": expected_period,
                "time": time,
                "power": power,
                "voltage": voltage,
                "soc": soc,
                "charge_sell": charge_sell,
            }
        )

    return validated_periods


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

    tou = _get_tou(hass, msg["entry_id"])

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

    tou = _get_tou(hass, msg["entry_id"])

    # Validate all periods before changing the draft.
    validated_periods = _validate_periods(msg["periods"])

    # Validate optional top-level settings.
    enabled = msg.get("enabled")
    battery_measurement_mode = msg.get("battery_measurement_mode")

    if "enabled" in msg and not isinstance(enabled, bool):
        raise HomeAssistantError("Invalid TOU enabled setting.")

    if "battery_measurement_mode" in msg and (not isinstance(battery_measurement_mode, int) or isinstance(battery_measurement_mode, bool)):
        raise HomeAssistantError("Invalid battery measurement mode.")

    # Only allow the expected message fields.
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

    # Update draft periods.
    for period in validated_periods:
        period_number = period["period"]

        for field_name in TOU_FIELDS:
            tou.update_draft(
                period=period_number,
                field_name=field_name,
                value=period[field_name],
            )

    # Update optional top-level settings.
    if "enabled" in msg:
        tou.update_draft_setting("enabled", enabled)

    if "battery_measurement_mode" in msg:
        tou.update_draft_setting(
            "battery_measurement_mode",
            battery_measurement_mode,
        )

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

    tou = _get_tou(hass, msg["entry_id"])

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
