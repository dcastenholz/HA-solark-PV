"""Sensor map for sensors that are not DIRECTLY backed by scaled and offset register reads."""

import calendar
import datetime as dt
import random
from typing import TYPE_CHECKING, TypeVar

from homeassistant.util import dt as dt_util

from ..helpers.fault_info import translate_fault_code_to_messages
from ..map.entry.binary_sensor_map_entry import BinaryProblemEntry, TimeOfUse_EnabledEntry
from ..map.entry.map_entry import MapEntry
from ..map.entry.sensor_map_entry import (
    BatteryMeasurementModeEntry,
    ConfigInfoEntry,
    DateTimeEntry,
    DiagnosticEntry,
    EnergyTotalIncreasingCalculatedEntry,
    GeneratorRelayEntry,
    PowerEntry,
    SensorMapEntry,
)
from ..map.sensor_map import SensorMap
from ..map.sensor_map_values import SensorMapValues

if TYPE_CHECKING:
    from ..data import SolArkData


TValue = TypeVar("TValue")


# ----------------------------
# Helpers
# ----------------------------
def require_value(value: TValue | None) -> TValue:
    """Require a value to be available."""
    if value is None:
        raise ValueError("Required register value is unavailable")
    return value


def int_to_month(month_int: int) -> str:
    """Return the month name for a month number."""
    if 1 <= month_int <= 12:
        return calendar.month_name[month_int]
    raise ValueError("Month must be between 1 and 12")


def get_mppt_phase_info(decimal_number: int) -> tuple[int, int]:
    """Return MPPT and phase counts from an encoded register value."""
    hex_tuple: tuple[str, str, str, str] = decimal_to_hex_tuple(decimal_number)
    info: tuple[int, int] = (
        combine_decimal_digits(int(hex_tuple[0]), int(hex_tuple[1])),
        combine_decimal_digits(int(hex_tuple[2]), int(hex_tuple[3])),
    )
    return info


def get_firmware(decimal_number: int) -> str:
    """Return a firmware version string from an encoded register value."""
    hex_tuple: tuple[str, ...] = decimal_to_hex_tuple(decimal_number)
    firmware: str = f"{hex_tuple[0]}.{hex_tuple[1]}.{hex_tuple[2]}.{hex_tuple[3]}"
    return firmware


def decimal_to_hex_tuple(decimal_number: int) -> tuple[str, str, str, str]:
    """Return a four-character uppercase hex tuple for a decimal value."""
    hex_str = f"{decimal_number:04X}"
    return hex_str[0], hex_str[1], hex_str[2], hex_str[3]


def combine_decimal_digits(a: int, b: int) -> int:
    """Combine two decimal digits into a two-digit integer."""
    return int(a) * 10 + int(b)


def plural(value: int, word: str) -> str:
    """Return a value and pluralized word."""
    return f"{value} {word}{'' if value == 1 else 's'}"


def split_bytes_uint16(value: int) -> tuple[int, int]:
    """Split a 16-bit integer into its high and low bytes."""
    return (value >> 8) & 0xFF, value & 0xFF


# ----------------------------------
# Post processed sensor method definitions
# ----------------------------------
def firmware_data_updated(entry: SensorMapEntry, runtime_data: SolArkData) -> None:
    """Update the firmware sensor value from firmware registers."""
    register_map = runtime_data.register_map

    firmware: str = f"M {get_firmware(require_value(register_map.INFO_FIRMWARE_M))} / "
    firmware += f"S {get_firmware(require_value(register_map.INFO_FIRMWARE_S))} / "
    firmware += f"C {get_firmware(require_value(register_map.INFO_FIRMWARE_C))}"

    runtime_data.set_map_value(entry, firmware)


def info_mppt_count_data_updated(entry: SensorMapEntry, runtime_data: SolArkData) -> None:
    """Update the MPPT count sensor value."""
    value = require_value(runtime_data.register_map.INFO_MPPT_PHASE_COUNTS_RAW)
    info: tuple[int, int] = get_mppt_phase_info(value)

    runtime_data.set_map_value(entry, plural(info[0], "MPPT"))


def info_phase_count_data_updated(entry: SensorMapEntry, runtime_data: SolArkData) -> None:
    """Update the phase count sensor value."""
    value = require_value(runtime_data.register_map.INFO_MPPT_PHASE_COUNTS_RAW)
    info: tuple[int, int] = get_mppt_phase_info(value)

    runtime_data.set_map_value(entry, plural(info[1], "phase"))


def system_date_time_data_updated(entry: SensorMapEntry, runtime_data: SolArkData) -> None:
    """Update the system date time sensor value from raw time registers."""
    register_map = runtime_data.register_map

    year_month = split_bytes_uint16(require_value(register_map.SYSTEM_TIME_YM_RAW))
    day_hour = split_bytes_uint16(require_value(register_map.SYSTEM_TIME_DH_RAW))
    minute_second = split_bytes_uint16(require_value(register_map.SYSTEM_TIME_MS_RAW))

    local_dt = dt_util.as_local(
        dt.datetime(
            2000 + year_month[0],
            year_month[1],
            day_hour[0],
            day_hour[1],
            minute_second[0],
            minute_second[1],
        )
    )

    runtime_data.set_map_value(entry, local_dt)  # ready for SensorDeviceClass.TIMESTAMP


def faultmsg_data_updated(entry: SensorMapEntry, runtime_data: SolArkData) -> None:
    """Update the fault message sensor value."""
    fault_code = require_value(runtime_data.register_map.FAULT_INFO_RAW)
    fault_message_list = translate_fault_code_to_messages(fault_code)

    runtime_data.set_map_value(entry, ", ".join(fault_message_list))


def pv_p_data_updated(entry: SensorMapEntry, runtime_data: SolArkData) -> None:
    """Update the total PV power sensor value."""
    register_map = runtime_data.register_map

    total_pv_power = require_value(register_map.PV1_P) + require_value(register_map.PV2_P) + require_value(register_map.PV3_P)

    runtime_data.set_map_value(entry, total_pv_power)


def totalgridbuy_e_data_updated(entry: SensorMapEntry, runtime_data: SolArkData) -> None:
    """Update total grid buy energy from discontiguous raw registers."""
    register_map = runtime_data.register_map

    high: int = require_value(register_map.TOTALGRIDBUY_E_HIGH_RAW)
    low: int = require_value(register_map.TOTALGRIDBUY_E_LOW_RAW)
    value_int: int = (high << 16) | low

    # We need to handle scale here because of the discontiguous component registers.
    scale = 0.1
    value_float: float = value_int * scale

    runtime_data.set_map_value(entry, value_float)


def has_fault_data_updated(entry: SensorMapEntry[bool], runtime_data: SolArkData) -> None:
    """Update the fault-state test sensor value."""
    # TODO - This is a placeholder for testing. Replace with actual logic to determine if the inverter has a fault.
    runtime_data.set_map_value(entry, random.choice([True, False]))


class SolArkSensorMap(SensorMap[MapEntry, SensorMapValues]):
    """Class that declares sensors that need custom code to process other data."""

    # ----------------------------------
    # Post processed sensor definitions
    # ----------------------------------
    FIRMWARE = DiagnosticEntry(
        key="firmware",
        name="Firmware Versions",
        set_sensor_value=firmware_data_updated,
    )
    MPPT_INFO = DiagnosticEntry(
        key="info_mppt_count",
        name="MPPT Count",
        set_sensor_value=info_mppt_count_data_updated,
    )
    PHASE_INFO = DiagnosticEntry(
        key="info_phase_count",
        name="Phase Count",
        set_sensor_value=info_phase_count_data_updated,
    )
    SYSTEM_DATE_TIME = DateTimeEntry(
        key="system_date_time",
        name="System Date Time",
        exclude_from_recorder=True,
        set_sensor_value=system_date_time_data_updated,
    )

    # TODO - Add 2 separate sensors or get concensus on changing entiity name(s) to match the SolArk documentation.
    # Caution - this is used by the hub to indicate a communication error with the device.
    # TODO - Another option is to create another entity, with the old one set to be not enabled by default.
    FAULTMSG = SensorMapEntry(
        key="faultmsg",
        name="Inverter error Message",
        icon="mdi:message-alert-outline",
        set_sensor_value=faultmsg_data_updated,
    )

    PV_P = PowerEntry(
        key="pv_p",
        name="PV Input Power",
        icon="mdi:solar-power",
        set_sensor_value=pv_p_data_updated,
    )
    TOTALGRIDBUY_E = EnergyTotalIncreasingCalculatedEntry(
        key="totalgridbuy_e",
        name="Total Grid Buy Energy",
        set_sensor_value=totalgridbuy_e_data_updated,
    )

    # TODO - This is a placeholder for testing. Replace with actual logic to determine if the inverter has a fault.
    HAS_FAULT = BinaryProblemEntry(
        key="has_fault",
        name="ZZ Has Inverter Fault",
        set_sensor_value=has_fault_data_updated,
    )

    GEN_RLY = GeneratorRelayEntry(key="gen_rly", name="Generator Relay")
    BATT_MEASURE_MODE = BatteryMeasurementModeEntry(
        key="batt_measure_mode",
        name="Battery Measurement Mode",
    )

    TIMEOFUSE_ENABLED = TimeOfUse_EnabledEntry(
        key="timeofuse_enabled",
        name="Time of Use Enabled",
        enabled_index=0,
    )
    TIMEOFUSE_ENABLED_MONDAY = TimeOfUse_EnabledEntry(
        key="timeofuse_enabled_mon",
        name="Time of Use Enabled - Monday",
        enabled_index=1,
    )
    TIMEOFUSE_ENABLED_TUESDAY = TimeOfUse_EnabledEntry(
        key="timeofuse_enabled_tue",
        name="Time of Use Enabled - Tuesday",
        enabled_index=2,
    )
    TIMEOFUSE_ENABLED_WEDNESDAY = TimeOfUse_EnabledEntry(
        key="timeofuse_enabled_wed",
        name="Time of Use Enabled - Wednesday",
        enabled_index=3,
    )
    TIMEOFUSE_ENABLED_THURSDAY = TimeOfUse_EnabledEntry(
        key="timeofuse_enabled_thu",
        name="Time of Use Enabled - Thursday",
        enabled_index=4,
    )
    TIMEOFUSE_ENABLED_FRIDAY = TimeOfUse_EnabledEntry(
        key="timeofuse_enabled_fri",
        name="Time of Use Enabled - Friday",
        enabled_index=5,
    )
    TIMEOFUSE_ENABLED_SATURDAY = TimeOfUse_EnabledEntry(
        key="timeofuse_enabled_sat",
        name="Time of Use Enabled - Saturday",
        enabled_index=6,
    )
    TIMEOFUSE_ENABLED_SUNDAY = TimeOfUse_EnabledEntry(
        key="timeofuse_enabled_sun",
        name="Time of Use Enabled - Sunday",
        enabled_index=7,
    )

    CONFIG_INFO = ConfigInfoEntry(key="config_info", name="Configuration Information")
