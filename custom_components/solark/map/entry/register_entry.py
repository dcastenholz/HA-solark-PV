"""Register map entries for modbus register-backed sensors."""

from abc import ABC
import logging
import math
from typing import TYPE_CHECKING, Self, TypedDict, Unpack

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import EntityCategory

from ..._entity_description.sensor_entity_description import NativeUnit
from ...ui_support.helpers.battery_settings import BatterySettings
from ...ui_support.time_of_use.time_of_use_charge_sell import TimeOfUse_Charge_Sell
from .map_entry import MapEntry_OptionalArgs
from .map_entry_data_type import DataType, NumericRegisterValueType
from .register_map_entry import RegisterMapEntry
from .sensor_class import SensorClass
from .time_of_use_period_mixin import TimeOfUsePeriodMixin

if TYPE_CHECKING:
    from ...data import SolArkData

_LOGGER = logging.getLogger(__name__)


# TODO - Disperse these classes into 2 or 3 files.
# TODO - Move to same file as RegisterMapEntry
class RegisterEntryOptional(MapEntry_OptionalArgs, TypedDict, total=False):
    """Optional keyword arguments for register-backed map entries."""

    device_class: SensorDeviceClass
    sensor_class: SensorClass

    state_class: SensorStateClass | None
    native_unit: NativeUnit

    scale: float
    offset: int

    writable: bool


# ----------------------------------
# Register Entry
# ----------------------------------
class RegisterNumericEntry[TSensorValue: NumericRegisterValueType](RegisterMapEntry[TSensorValue], ABC):
    """Base class for all numeric value registrer based sensors."""

    data_type: DataType

    def __init__(
        self,
        address: int,
        key: str,
        name: str,
        data_type: DataType = DataType.INT16,
        **kwargs: Unpack[RegisterEntryOptional],
    ) -> None:
        """Initialize a numeric register entry."""
        super().__init__(address, key, name, **kwargs)

        self.data_type = data_type

    @property
    def register_length(self) -> int:
        """Calculate the register count based on the data type, including string length if applicable."""
        if self.data_type in (DataType.INT16, DataType.UINT16):
            return 1
        if self.data_type in (DataType.INT32, DataType.UINT32):
            return 2
        if self.data_type in (DataType.INT64, DataType.UINT64):
            return 4
        raise ValueError(f"Unknown DataType {self.data_type} for {self._entity_description.key}")


class RegisterIntEntry(RegisterNumericEntry[int]):
    """Class for all modbus integer register backed integer sensors.

    Adds:
        logic for setting base value and sensor value
    """

    def __init__(
        self, address: int, key: str, name: str, data_type: DataType = DataType.INT16, **kwargs: Unpack[RegisterEntryOptional]
    ) -> None:
        """Initialize an integer register entry."""
        super().__init__(address, key, name, data_type, **kwargs)


class RegisterBitFieldEntry(RegisterIntEntry):
    """Register-backed integer that exposes its bits individually.

    NOTE: Use RegisterIntEntry unless there is the potential to write to the register.

    Bit zero is the least significant bit. The bit width is determined by the
    configured data type, so this supports 16-, 32-, and 64-bit values.
    """

    def __init__(
        self, address: int, key: str, name: str, data_type: DataType = DataType.UINT16, **kwargs: Unpack[RegisterEntryOptional]
    ) -> None:
        """Initialize an unsigned bitfield register entry."""
        super().__init__(address, key, name, data_type, **kwargs)

    @property
    def bit_width(self) -> int:
        """Return the number of bits in the configured register value."""
        return self.register_length * 16

    def get_bit(self, bit_index: int, runtime_data: SolArkData) -> bool | None:
        """Return whether the requested zero-based bit is set."""
        if not 0 <= bit_index < self.bit_width:
            raise IndexError(f"Bit index {bit_index} outside valid range 0..{self.bit_width - 1}")

        value = runtime_data.register_values.require(self)

        # Mask signed values to the register width before extracting a bit.
        unsigned_value = value & ((1 << self.bit_width) - 1)
        return bool((unsigned_value >> bit_index) & 1)


class RegisterFloatEntry(RegisterNumericEntry[float]):
    """Class for all modbus float register backed float sensors.

    Adds:
        logic for setting base value and sensor value
        offset value for the register
        scale value for the register
    """

    offset: int
    scale: float

    DEFAULTS = {
        "offset": 0,
        "scale": 1.0,
    }

    def __init__(
        self, address: int, key: str, name: str, data_type: DataType = DataType.INT16, **kwargs: Unpack[RegisterEntryOptional]
    ) -> None:
        """Initialize a floating-point register entry."""
        super().__init__(address, key, name, data_type, **kwargs)

        # -----------------------------
        # Store fields using kwargs merged with DEFAULTS
        # -----------------------------
        self.offset = self.opts["offset"]
        self.scale = self.opts["scale"]

    def calc_sensor_value(self: Self, runtime_data: SolArkData) -> None:
        """Return the integer value of the first 2 bits of the register value."""
        register_value: float | None = runtime_data.register_values.require(self)

        value: float | None = None

        if register_value is not None:
            value = (register_value - self.offset) * self.scale

        runtime_data.set_map_value(self, value)

    # @property
    # def sensor_value(self) -> float | None:
    #     """Return the scaled and offset sensor value."""
    #     return self._sensor_value

    # @sensor_value.setter
    # def sensor_value(self: Self, value: float) -> None:
    #     """Set the scaled and offset sensor value from a raw register value."""
    #     self._sensor_value = (value - self.offset) * self.scale


# ----------------------------
# Grid Relay
# ----------------------------
class GridRelayEntry(RegisterIntEntry):
    """Register entry for grid relay state."""

    DynamicIcon = {
        0: "mdi:electric-switch",
        1: "mdi:electric-switch-closed",
    }

    DEFAULTS = {
        "state_class": None,
        "sensor_class": SensorClass.GRID_RELAY,
    }


# ----------------------------
# String
# ----------------------------
class StringEntry(RegisterMapEntry[str]):
    """Class for all modbus string register backed string sensors.

    Adds:
        logic for setting base value and sensor value
        the length of the register range to read for string entries
    """

    # TODO - Should we just combine with SerialNumber???  Depends on potential reuse.
    length: int

    def __init__(
        self,
        address: int,
        key: str,
        name: str,
        length: int,
        **kwargs: Unpack[RegisterEntryOptional],
    ) -> None:
        """Initialize a string register entry."""
        self.length = length

        super().__init__(address, key, name, **kwargs)

    def _validate(self):
        # StringEntry must have string_register_length defined
        if self.length is None:
            raise ValueError(f"StringEntry {self._entity_description.key} must have length")

    @property
    def register_length(self) -> int:
        """Return the configured string register length."""
        if not self.length:
            raise ValueError(f"StringEntry missing length for {self._entity_description.key}")
        if self.length < 1:
            raise ValueError(f"StringEntry with length < 1 for {self._entity_description.key}")
        return self.length


# ----------------------------
# Serial Number Entry
# ----------------------------
class SerialNumberEntry(StringEntry):
    """String register entry for the inverter serial number."""

    # TODO - Make sure this is called!!!
    def _post_process(self: Self, runtime_data: SolArkData) -> None:
        """Save the serial number to the device info serial number property."""

        # TODO - This must be moved to a location where it will only be run if the register is read
        # just prior to it running.  _post_process is a sledgehammer
        from ...helpers.device_registry_helper import DeviceRegistryHelper

        DeviceRegistryHelper.handle_serial_number_change(runtime_data, str(runtime_data.register_values.get(self)))


# ----------------------------
# Raw Value
# ----------------------------
class RawValueEntry(RegisterIntEntry):
    """Values read from registers that are NOT normally displayed in UI screens.

    These are values that change over time and will produce history if enabled.
    """

    DEFAULTS = {
        "icon": "mdi:code-braces",
        "entity_category": EntityCategory.DIAGNOSTIC,
        "state_class": SensorStateClass.MEASUREMENT,
        "name_prefix": "Raw Value: ",
    }


# ----------------------------
# Raw Info
# ----------------------------
class RawInfoEntry(RegisterIntEntry):
    """Values read from registers that are NOT normally displayed in UI screens.

    These are mostly static values that do not typically change over time.
    """

    DEFAULTS = {
        "icon": "mdi:code-braces",
        "entity_category": EntityCategory.DIAGNOSTIC,
        "state_class": None,
        "name_prefix": "Raw Info: ",
    }


# ----------------------------
# Raw Value System Time
# ----------------------------
# TODO - Get rid of this class???
class RawValueSystemTimeEntry(RawInfoEntry):
    """Values read from registers that are NOT normally displayed in UI screens.

    These are values that are based on the inverter system time but are specifically
    excluded from history to avoid pointless database entries.
    """

    DEFAULTS = {
        # "exclude_from_recorder": True,
    }


# ----------------------------
# Grid Voltage
# ----------------------------
class GridVoltageEntry(RegisterFloatEntry):
    """Register entry for grid voltage values."""

    DEFAULTS = {
        "icon": "mdi:flash",
        "scale": 0.1,
        "native_unit": NativeUnit.V,
        "state_class": SensorStateClass.MEASUREMENT,
    }


# ----------------------------
# Battery Voltage
# ----------------------------
class BatteryVoltageEntry(RegisterFloatEntry):
    """Register entry for battery voltage values."""

    DEFAULTS = {
        "icon": "mdi:battery-plus-outline",
        "scale": 0.01,
        "native_unit": NativeUnit.V,
        "state_class": SensorStateClass.MEASUREMENT,
    }


# ----------------------------
# PV Voltage
# ----------------------------
class PVVoltageEntry(RegisterFloatEntry):
    """Register entry for photovoltaic voltage values."""

    DEFAULTS = {
        "icon": "mdi:solar-power",
        "scale": 0.1,
        "native_unit": NativeUnit.V,
        "state_class": SensorStateClass.MEASUREMENT,
    }


# ----------------------------
# Frequency
# ----------------------------
class FrequencyEntry(RegisterFloatEntry):
    """Register entry for frequency values."""

    DEFAULTS = {
        "icon": "mdi:sine-wave",
        "scale": 0.01,
        "native_unit": NativeUnit.HZ,
        "device_class": SensorDeviceClass.FREQUENCY,
        "state_class": SensorStateClass.MEASUREMENT,
    }


# ----------------------------
# Current
# ----------------------------
class CurrentEntry(RegisterFloatEntry):
    """Register entry for current values."""

    DEFAULTS = {
        "scale": 0.01,
        "native_unit": NativeUnit.A,
        "device_class": SensorDeviceClass.CURRENT,
        "state_class": SensorStateClass.MEASUREMENT,
    }


# ----------------------------
# Battery Current
# ----------------------------
class BatteryCurrentEntry(RegisterIntEntry):
    """Register entry for battery current values."""

    DEFAULTS = {
        "icon": "mdi:current-dc",
        "native_unit": NativeUnit.A,
        "device_class": SensorDeviceClass.CURRENT,
        "state_class": SensorStateClass.MEASUREMENT,
    }


# ----------------------------
# Battery Capacity
# ----------------------------
class BatteryCapacityEntry(RegisterIntEntry):
    """Register entry for amp-hour capacity values."""

    DEFAULTS = {
        "icon": "mdi:battery",
        "native_unit": NativeUnit.AH,
        "state_class": None,
    }


# ----------------------------
# Power
# ----------------------------
class PowerEntry(RegisterIntEntry):
    """Register entry for power values."""

    DEFAULTS = {
        "device_class": SensorDeviceClass.POWER,
        "native_unit": NativeUnit.WATT,
        "state_class": SensorStateClass.MEASUREMENT,
    }


# ----------------------------
# Energy
# ----------------------------
class EnergyEntry(RegisterFloatEntry):
    """Register entry for energy values."""

    DEFAULTS = {
        "scale": 0.1,
        "native_unit": NativeUnit.KWH,
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL,
    }


# ----------------------------
# Energy Total Increasing
# ----------------------------
class EnergyTotalIncreasingEntry(EnergyEntry):
    """Register entry for total increasing energy values."""

    DEFAULTS = {
        "state_class": SensorStateClass.TOTAL_INCREASING,
    }


# ----------------------------
# Temperature
# ----------------------------
class TemperatureEntry(RegisterFloatEntry):
    """Register entry for temperature values."""

    DEFAULTS = {
        "scale": 0.1,
        "offset": 1000,
        "native_unit": NativeUnit.CELSIUS,
        "device_class": SensorDeviceClass.TEMPERATURE,
        "state_class": SensorStateClass.MEASUREMENT,
    }


# ----------------------------
# Enabled/Disabled
# ----------------------------
class EnabledDisabledEntry(RegisterIntEntry):
    """Register entry for time-of-use time values."""

    DynamicIcon = {
        0: "mdi:checkbox-blank-circle-outline",
        1: "mdi:checkbox-marked-circle-outline",
    }

    DEFAULTS = {
        "sensor_class": SensorClass.ENABLED_DISABLED,
    }


# ----------------------------
# State of Charge
# ----------------------------
class SOCEntry(RegisterIntEntry):
    """Register entry for state of charge values."""

    DEFAULTS = {
        "native_unit": NativeUnit.PERCENT,
        "device_class": SensorDeviceClass.BATTERY,
        "state_class": SensorStateClass.MEASUREMENT,
    }


# ----------------------------
# Time of Use Enabled
# ----------------------------
class TimeOfUse_EnabledEntry(RegisterBitFieldEntry):
    """Values read from registers that are NOT normally displayed in UI screens.

    These are values that change over time and will produce history if enabled.
    """

    DEFAULTS = {
        "icon": "mdi:code-braces",
        "entity_category": EntityCategory.DIAGNOSTIC,
        "name_prefix": "Raw Bitfield: ",
        "writable": True,
    }

    def encode_and_validate_sensor_value_to_register_values(self, value, runtime_data) -> list[int]:
        """Encode a sensor value as one or more Modbus register values."""
        if not 0 <= value <= 0xFF:
            raise ValueError("Time of Use enablement must fit within 8 bits.")

        register_mask = (1 << self.bit_width) - 1
        current_value = self.require_sensor_value(runtime_data)
        preserved_bits = current_value & register_mask & ~0xFF

        return [preserved_bits | value]


# ----------------------------
# Time of Use Time
# ----------------------------
class TimeOfUse_TimeEntry(TimeOfUsePeriodMixin, RegisterIntEntry):
    """Register entry for time-of-use time values."""

    _entry_key_suffix = "time"
    _entry_name_suffix = "Time"

    DEFAULTS = {
        "icon": "mdi:clock-outline",
        "sensor_class": SensorClass.TIME_OF_USE_TIME,
    }

    def encode_and_validate_sensor_value_to_register_values(self, value, runtime_data) -> list[int]:
        """Encode a sensor value as one or more Modbus register values."""

        """Validate encoded register values before writing."""
        hours, minutes = divmod(value, 100)

        if not 0 <= hours <= 23 or not 0 <= minutes <= 59:
            # TODO - Fix error message. Use 00:00 AM to 11:59 PM
            raise ValueError("Period {self.period} Starting Time must be between 0000 and 2359 in HHMM format.")

        return [value]


# ----------------------------
# Time of Use Power
# ----------------------------
class TimeOfUse_PowerEntry(TimeOfUsePeriodMixin, PowerEntry):
    """Register entry for time-of-use power values."""

    _entry_key_suffix = "power"
    _entry_name_suffix = "Power"

    charge_sell: int

    def encode_and_validate_sensor_value_to_register_values(self, value, runtime_data) -> list[int]:
        """Encode a sensor value as one or more Modbus register values."""

        """Validate encoded register values before writing."""
        from ...ui_support.time_of_use.time_of_use_period import _REGISTER_ENTRIES  # noqa: PLC0415

        # TODO - Move these calls into the Time of Use classes.
        charging: bool = _REGISTER_ENTRIES[self.period].charge_sell == TimeOfUse_Charge_Sell.CHARGE_SELL_CHARGE
        selling: bool = _REGISTER_ENTRIES[self.period].charge_sell == TimeOfUse_Charge_Sell.CHARGE_SELL_SELL

        battery_settings = BatterySettings.from_register_map(runtime_data)

        if charging and not (0 <= value <= battery_settings.max_charge_power):
            raise ValueError(f"Period {self.period} charging Power must be between 0 and {battery_settings.max_charge_power} watts.")

        if selling and not 0 <= value <= battery_settings.max_sell_power:
            raise ValueError(f"Period {self.period} selling Power must be between 0 and {battery_settings.max_sell_power} watts.")

        return [value]


# ----------------------------
# Time of Use Voltage
# ----------------------------
class TimeOfUse_VoltageEntry(TimeOfUsePeriodMixin, BatteryVoltageEntry):
    """Register entry for time-of-use voltage values."""

    _entry_key_suffix = "voltage"
    _entry_name_suffix = "Voltage"

    def encode_and_validate_sensor_value_to_register_values(self, value, runtime_data) -> list[int]:
        """Encode a sensor value as one or more Modbus register values."""

        if not math.isfinite(value):
            raise ValueError("Battery voltage must be finite.")

        if self.scale == 0:
            raise ValueError("Battery voltage scale cannot be zero.")

        encoded_value = round(value / self.scale + self.offset)

        """Validate encoded register values before writing."""

        battery_settings = BatterySettings.from_register_map(runtime_data)

        min_value: float = max(battery_settings.battery_low_voltage, battery_settings.min_operating_voltage)
        max_value: float = battery_settings.max_operating_voltage

        if value < min_value:
            raise ValueError(f"Period {self.period} Voltage too low. Must be at least {min_value} volts.")

        if value > max_value:
            raise ValueError(f"Period {self.period} Voltage too high. Must be no greater than {max_value} volts.")

        return [encoded_value]


# ----------------------------
# Time of Use State-of-charge
# ----------------------------
class TimeOfUse_SOC(TimeOfUsePeriodMixin, SOCEntry):
    """Register entry for time-of-use voltage values."""

    _entry_key_suffix = "soc"
    _entry_name_suffix = "SOC"

    def encode_and_validate_sensor_value_to_register_values(self, value, runtime_data) -> list[int]:
        """Encode a sensor value as one or more Modbus register values."""

        """Validate encoded register values before writing."""

        battery_settings = BatterySettings.from_register_map(runtime_data)

        # TODO - If off grid or power out, the battery can go down to shutdown. Should we change this?
        min_value: int = battery_settings.battery_low_soc
        max_value: int = 100

        if value < min_value:
            raise ValueError(f"Period {self.period} SOC too low. Must be at least {min_value}%.")

        if value > max_value:
            raise ValueError(f"Period {self.period} SOC too high. Must be no greater than {max_value}%.")

        return [value]


# ----------------------------
# Time Of Use Charge/Sell
# ----------------------------
class TimeOfUse_ChargeSellEntry(TimeOfUsePeriodMixin, RegisterBitFieldEntry):
    """Register entry for time of use charge/sell enabled."""

    _entry_key_suffix = "charge_sell"
    _entry_name_suffix = "Charge/Sell"

    DynamicIcon = {
        0: "mdi:electric-switch",
        1: "mdi:electric-switch-closed",
        2: "mdi:electric-switch-closed",
    }

    DEFAULTS = {
        "state_class": None,
        "sensor_class": SensorClass.TIME_OF_USE_CHARGE_SELL,
    }

    # @property
    # def data_value(self) -> int | None:
    #     """Return the integer value of the first 2 bits of the register value."""
    #     bit0 = self.get_bit(0)
    #     bit1 = self.get_bit(1)
    #     return None if bit0 is None or bit1 is None else int(bit0) | (int(bit1) << 1)

    def calc_sensor_value(self: Self, runtime_data: SolArkData) -> None:
        """Return the integer value of the first 2 bits of the register value."""
        bit0 = self.get_bit(0, runtime_data)
        bit1 = self.get_bit(1, runtime_data)
        # TODO - should we return 0 or None for any situation where the register is not read? Or is that even possible?
        # value = None if bit0 is None or bit1 is None else int(bit0) | (int(bit1) << 1)
        value = 0 if bit0 is None or bit1 is None else int(bit0) | (int(bit1) << 1)

        runtime_data.set_map_value(self, value)

    def encode_and_validate_sensor_value_to_register_values(self, value, runtime_data) -> list[int]:
        """Encode a sensor value as one or more Modbus register values."""
        register_mask = (1 << self.bit_width) - 1

        current_value = self.require_sensor_value(runtime_data)
        encoded_value = (current_value & register_mask & ~0x03) | value

        """Validate the encoded Time of Use charge/sell register value."""
        field_value = value & 0x03

        if field_value == 3:
            raise ValueError(
                "Per SolArk docs: NOTE: DO NOT ENABLE BOTH CHARGE AND SELL BOXES "
                "DURING ANY TIME BLOCK, BECAUSE IT MAY CAUSE UNINTENDED BEHAVIOR."
            )

        if not 0 <= field_value <= 2:
            # TODO - Better error message
            raise ValueError("Period {self.period} Charge/Sell value must be Charge, Sell, or None.")

        return [encoded_value]
