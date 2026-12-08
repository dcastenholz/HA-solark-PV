"""WebSocket commands for Sol-Ark Time of Use settings."""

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


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/get_tou",
        probatio.Required("entry_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_tou(hass, connection, msg) -> None:
    """Return the current TOU settings."""
    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to read TOU settings.")

    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        raise HomeAssistantError("Sol-Ark config entry was not found.")

    # TODO:
    # Read the actual register values through the SolArk coordinator/client.
    #
    # Expected response:
    #
    # {
    #     "batt_measure_mode_raw": 0,
    #     "periods": [
    #         {
    #             "period": 1,
    #             "time": 600,
    #             "power": 8000,
    #             "voltage": 49.0,
    #             "soc": 35,
    #             "charge_sell": 3,
    #         },
    #         ...
    #     ],
    # }

    raise HomeAssistantError("TOU register reading has not been implemented yet.")


@websocket_api.websocket_command(
    {
        probatio.Required("type"): "solark/set_tou",
        probatio.Required("entry_id"): str,
        probatio.Required("periods"): list,
    }
)
@websocket_api.async_response
async def websocket_set_tou(hass, connection, msg) -> None:
    """Receive all six edited TOU periods."""
    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to change TOU settings.")

    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        raise HomeAssistantError("Sol-Ark config entry was not found.")

    periods = msg["periods"]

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

        if not isinstance(power, int) or isinstance(power, bool) or not 0 <= power <= 65535:
            raise HomeAssistantError(f"Invalid power in TOU period {expected_period}.")

        if not isinstance(voltage, (int, float)) or isinstance(voltage, bool) or not 0 <= voltage <= 6553.5:
            raise HomeAssistantError(f"Invalid voltage in TOU period {expected_period}.")

        if not isinstance(soc, int) or isinstance(soc, bool) or not 0 <= soc <= 100:
            raise HomeAssistantError(f"Invalid SOC in TOU period {expected_period}.")

        if not isinstance(charge_sell, int) or isinstance(charge_sell, bool) or charge_sell not in (0, 1, 2, 3):
            raise HomeAssistantError(f"Invalid Charge/Sell setting in TOU period {expected_period}.")

        validated_periods.append(dict(period))

    # TODO:
    # Implement the actual Modbus register writes here.
    #
    # Register keys for period N:
    # timeofuse_N_time
    # timeofuse_N_power
    # timeofuse_N_voltage
    # timeofuse_N_soc
    # timeofuse_N_charge_sell
    #
    # All six periods are provided in validated_periods.

    raise HomeAssistantError("TOU register writing has not been implemented yet.")


def register_commands(hass: HomeAssistant) -> None:
    """Register the TOU WebSocket commands."""
    websocket_api.async_register_command(hass, websocket_get_tou)
    websocket_api.async_register_command(hass, websocket_set_tou)
