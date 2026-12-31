from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import Enum, StrEnum
from typing import Any, Generic, Optional, TypeVar, Union, cast, overload

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfTemperature,
)

_LOGGER = logging.getLogger(__name__)


class BatteryChargeHelper(StrEnum):
    AH = "Ah"


# ----------------------------------
# Native Unit of Measurement Enum
# ----------------------------------
class NativeUnit(Enum):
    KWH = UnitOfEnergy.KILO_WATT_HOUR
    WATT = UnitOfPower.WATT
    V = UnitOfElectricPotential.VOLT
    A = UnitOfElectricCurrent.AMPERE
    AH = BatteryChargeHelper.AH
    CELSIUS = UnitOfTemperature.CELSIUS
    PERCENT = PERCENTAGE
    HZ = UnitOfFrequency.HERTZ
    NONE = None  # for sensors without a unit


# ----------------------------------
# Device Class Enum
# ----------------------------------
class DeviceClass(Enum):
    ENERGY = SensorDeviceClass.ENERGY
    POWER = SensorDeviceClass.POWER
    VOLTAGE = SensorDeviceClass.VOLTAGE
    CURRENT = SensorDeviceClass.CURRENT
    TEMPERATURE = SensorDeviceClass.TEMPERATURE
    BATTERY = SensorDeviceClass.BATTERY
    NONE = None  # for sensors without a device class


# ----------------------------------
# State Class Enum
# ----------------------------------
class StateClass(Enum):
    TOTAL = SensorStateClass.TOTAL
    TOTAL_INCREASING = SensorStateClass.TOTAL_INCREASING
    MEASUREMENT = SensorStateClass.MEASUREMENT
    NONE = None  # for sensors without a state class


# ----------------------------------
# Data Type Enum
# ----------------------------------
class DataType(Enum):
    INT16 = "int16"
    UINT16 = "uint16"
    INT32 = "int32"
    UINT32 = "uint32"
    INT64 = "int64"
    UINT64 = "uint64"
    STRING = "string"


RegisterValue = Union[int, float, str, None]
NumericValue = Union[int, float]
DIAGNOSTIC = EntityCategory.DIAGNOSTIC
# TODO - Add config entities
CONFIG = EntityCategory.CONFIG

TValue = TypeVar("TValue")


# ----------------------------------
# Register Map Entry
# ----------------------------------
@dataclass(frozen=True)
class RegisterMapEntry[TValue]:
    key: str
    data_type: DataType
    name: str
    source_is_register_read: bool = True  # True if value comes directly from register read, False if calculated from other values
    address: int = -1
    icon: str = ""
    scale: float = 1.0
    offset: int = 0
    string_register_length: int | None = None  # Only needed for string registers to know how many registers to read
    native_unit_of_measurement: NativeUnit = NativeUnit.NONE
    device_class: DeviceClass = DeviceClass.NONE
    state_class: StateClass = StateClass.NONE
    entity_registry_enabled_default: bool = True
    entity_category: EntityCategory | None = None
    post_process_method: Optional[Callable[[Any, RegisterMapEntry], None]] = None
    description: str | None = None
    ha_platform: str | None = None  # Optional platform override (number, switch, time)
    step: float | None = None  # Optional step value for number entities
    min_value: float | None = None  # Optional min value for number entities
    max_value: float | None = None  # Optional max value for number entities

    # ----------------------------------
    # Descriptor methods to minimize code changes required for holding the register values in instances of SolArkRegisterMap
    # ----------------------------------
    @overload
    def __get__(
        self,
        instance: None,
        owner: type[RegisterMap[Any]],
    ) -> RegisterMapEntry[TValue]: ...

    @overload
    def __get__(
        self,
        instance: RegisterMap[Any],
        owner: type[RegisterMap[Any]] | None = None,
    ) -> TValue | None: ...

    def __get__(
        self,
        instance: RegisterMap[Any] | None,
        owner: type[RegisterMap[Any]] | None = None,
    ) -> RegisterMapEntry[TValue] | TValue | None:
        """Return the register definition or its instance-specific value.

        When accessed through the class, return this RegisterMapEntry descriptor,
        which provides the register's metadata and definition.

        When accessed through a RegisterMap instance, return the value stored
        for this entry in that instance's register state, or None if no value
        has been stored.
        """
        if instance is None:
            return self

        return cast(TValue | None, instance.get_register_value(self))

    def __set__(
        self,
        instance: RegisterMap[Any],
        value: TValue | None,
    ) -> None:
        """Set the instance-specific value for this register entry.

        Store the supplied value in the owning RegisterMap instance rather
        than modifying the shared class-level register definition. Passing
        None clears the stored value.
        """
        instance.set_register_value(self, value)

    def __post_init__(self):
        if self.source_is_register_read:
            # If reading directly from register, address must be non-negative
            if self.address < 0:
                raise ValueError(f"RegisterMapEntry {self.key} must have a non-negative address if source_is_register_read is True")

            # If reading directly from register, STRING type must have string_register_length defined
            if self.data_type == DataType.STRING and self.string_register_length is None:
                raise ValueError(f"STRING type RegisterMapEntry {self.key} must have string_register_length")

        else:
            # If not read from register, must have a post_process_method
            if self.post_process_method is None:
                raise ValueError(f"RegisterMapEntry {self.key} must have post_process_method if source_is_register_read is False")

            # If not read from register, address must be -1
            if self.address != -1:
                raise ValueError(f"RegisterMapEntry {self.key} should not have an address since it's not read directly from a register")

    def post_process(self, register_map: Any) -> None:
        if self.post_process_method is not None:
            try:
                self.post_process_method(register_map, self)
            except Exception:
                _LOGGER.exception("Error post-processing register %s", self.key)

    @property
    def register_length(self) -> int:
        """Calculate the register count based on the data type, including string length if applicable."""
        if self.data_type in (DataType.INT16, DataType.UINT16):
            return 1
        if self.data_type in (DataType.INT32, DataType.UINT32):
            return 2
        if self.data_type in (DataType.INT64, DataType.UINT64):
            return 4
        if self.data_type == DataType.STRING:
            if not self.string_register_length:
                raise ValueError(f"STRING type missing string_register_length for {self.key}")
            if self.string_register_length < 1:
                raise ValueError(f"STRING with string_register_length < 1 for {self.key}")
            return self.string_register_length
        raise ValueError(f"Unknown DataType {self.data_type} for {self.key}")

    def from_register_map_entry(self) -> dict[str, Any]:
        """Convert the RegisterMapEntry into common entity description arguments."""
        return {
            "name": self.name,
            "key": self.key,
            "native_unit_of_measurement": self.native_unit_of_measurement.value if self.native_unit_of_measurement else None,
            "device_class": self.device_class.value if self.device_class else None,
            "state_class": self.state_class.value if self.state_class else None,
            "icon": self.icon or None,
            "entity_registry_enabled_default": self.entity_registry_enabled_default,
            "entity_category": self.entity_category,
            "description": self.description,
            "address": self.address,
            "native_min_value": self.min_value,
            "native_max_value": self.max_value,
            "native_step": self.step,
            "scale": self.scale,
        }


@dataclass
class RegisterMapEntryState:
    register_value: RegisterValue = None
    last_read_successful: bool = False


# ----------------------------------
# Type variable for the real subclass
# ----------------------------------
T = TypeVar("T", bound="RegisterMap")


# ----------------------------------
# Register Map
# ----------------------------------
class RegisterMap(Generic[T]):
    """Base class for register maps that collects RegisterMapEntry class attributes across inheritance."""

    def __init__(self):
        # Collect all RegisterMapEntry attributes from the class and parent classes.
        entries: dict[str, RegisterMapEntry[Any]] = {}

        for base in reversed(type(self).__mro__):
            for name, value in vars(base).items():
                if isinstance(value, RegisterMapEntry):
                    entries[name] = value

        self._map: dict[str, RegisterMapEntry[Any]] = entries

        # Sorted list of entries by address.
        self._sorted: list[RegisterMapEntry[Any]] = sorted(entries.values(), key=lambda entry: entry.address)

        # Store runtime values separately from the class-level register definitions.
        self._entries_by_key: dict[str, RegisterMapEntry[Any]] = {}

        for entry in entries.values():
            if entry.key in self._entries_by_key:
                raise ValueError(f"Duplicate RegisterMapEntry key {entry.key}")

            self._entries_by_key[entry.key] = entry

        self._entry_states: dict[str, RegisterMapEntryState] = {key: RegisterMapEntryState() for key in self._entries_by_key}

        # Error flag.
        self._error: bool = False

        self._validate_register_ranges()

    def _validate_register_ranges(self) -> None:
        """Validate that register-backed entries do not overlap."""
        entries = sorted(
            self.entries_register_read,
            key=lambda entry: entry.address,
        )

        for previous, current in zip(entries, entries[1:]):
            previous_end = previous.address + previous.register_length - 1

            if current.address <= previous_end:
                raise ValueError(f"Register overlap between {previous.key} and {current.key}")

    def _get_entry_state(
        self,
        entry: RegisterMapEntry[Any],
    ) -> RegisterMapEntryState:
        """Get the runtime state for an entry belonging to this register map."""
        map_entry = self._entries_by_key.get(entry.key)

        if map_entry is not entry:
            raise ValueError(f"RegisterMapEntry {entry.key} does not belong to this register map")

        return self._entry_states[entry.key]

    def get_register_value(
        self,
        entry: RegisterMapEntry[Any],
    ) -> RegisterValue:
        """Get the runtime value for a register map entry."""
        return self._get_entry_state(entry).register_value

    def set_register_value(
        self,
        entry: RegisterMapEntry[Any],
        value: RegisterValue,
    ) -> None:
        """Set the runtime value for a register map entry."""
        self._get_entry_state(entry).register_value = value

    def get_last_read_successful(
        self,
        entry: RegisterMapEntry[Any],
    ) -> bool:
        """Get whether the last read of a register map entry was successful."""
        return self._get_entry_state(entry).last_read_successful

    def set_last_read_successful(
        self,
        entry: RegisterMapEntry[Any],
        value: bool,
    ) -> None:
        """Set whether the last read of a register map entry was successful."""
        self._get_entry_state(entry).last_read_successful = value

    def is_error(self) -> bool:
        """Return whether an error occurred."""
        return self._error

    def set_error(self, value: bool = True):
        """Set error flag."""
        self._error = value

    def __getitem__(self, key: str) -> RegisterMapEntry:
        return self._map[key]

    def __iter__(self) -> Iterator[RegisterMapEntry]:
        return iter(self._sorted)

    def as_dict(self) -> dict[str, RegisterValue]:
        return {entry.key: self.get_register_value(entry) for entry in self._sorted}

    def sensor_types(self) -> dict[str, Any]:
        """Return the sensor types."""
        from .sensor_entity_description import SolArkModbusSensorEntityDescription

        allowed = {
            "name",
            "key",
            "device_class",
            "state_class",
            "native_unit_of_measurement",
            "icon",
            "entity_category",
            "entity_registry_enabled_default",
            "address",
        }
        return {
            entry.key: SolArkModbusSensorEntityDescription(**{k: v for k, v in entry.from_register_map_entry().items() if k in allowed})
            for entry in self._sorted
            if entry.ha_platform in (None, "sensor")
        }

    def number_types(self) -> dict[str, Any]:
        """Return the number types."""
        from .number import SolArkModbusNumberEntityDescription

        allowed = {
            "name",
            "key",
            "device_class",
            "native_unit_of_measurement",
            "icon",
            "entity_category",
            "entity_registry_enabled_default",
            "address",
            "native_min_value",
            "native_max_value",
            "native_step",
            "scale",
        }
        return {
            entry.key: SolArkModbusNumberEntityDescription(**{k: v for k, v in entry.from_register_map_entry().items() if k in allowed})
            for entry in self._sorted
            if entry.ha_platform == "number"
        }

    def switch_types(self) -> dict[str, Any]:
        """Return the switch types."""
        from .switch import SolArkModbusSwitchEntityDescription

        allowed = {
            "name",
            "key",
            "device_class",
            "icon",
            "entity_category",
            "entity_registry_enabled_default",
            "address",
        }
        return {
            entry.key: SolArkModbusSwitchEntityDescription(**{k: v for k, v in entry.from_register_map_entry().items() if k in allowed})
            for entry in self._sorted
            if entry.ha_platform == "switch"
        }

    def time_types(self) -> dict[str, Any]:
        """Return the time types."""
        from .time import SolArkModbusTimeEntityDescription

        allowed = {
            "name",
            "key",
            "device_class",
            "icon",
            "entity_category",
            "entity_registry_enabled_default",
            "address",
        }
        return {
            entry.key: SolArkModbusTimeEntityDescription(**{k: v for k, v in entry.from_register_map_entry().items() if k in allowed})
            for entry in self._sorted
            if entry.ha_platform == "time"
        }

    def select_types(self) -> dict[str, Any]:
        """Return the select types."""
        from .select import SolArkModbusSelectEntityDescription

        allowed = {
            "name",
            "key",
            "device_class",
            "icon",
            "entity_category",
            "entity_registry_enabled_default",
            "address",
            "options",
        }

        # Default options for TOU Charge & Sell
        tou_options = ["None", "Charge", "Sell", "Charge & Sell"]

        return {
            entry.key: SolArkModbusSelectEntityDescription(
                **{k: v for k, v in entry.from_register_map_entry().items() if k in allowed},
                options=tou_options,
            )
            for entry in self._sorted
            if entry.ha_platform == "select"
        }

    def init(self) -> None:
        """Initialize the register map before reading registers."""
        self.set_error(False)

        for state in self._entry_states.values():
            state.last_read_successful = False

    #
    # Iterators
    #
    @property
    def entries_register_read(self) -> Iterator[RegisterMapEntry]:
        """Return all register map entries that are read directly from registers."""
        for entry in self:
            if entry.source_is_register_read:
                yield entry

    @property
    def entries_post_process(self) -> Iterator[RegisterMapEntry]:
        """Return all register map entries that have a post_process_method."""
        for entry in self:
            if entry.post_process_method is not None:
                yield entry

    def entries_register_read_in_range(self, start: RegisterMapEntry, end: RegisterMapEntry | None = None) -> Iterator[RegisterMapEntry]:
        """Yield registers from start to end (inclusive). If end is None, yield only start."""

        if end is None:  # if end is None, just use start
            end = start

        for entry in self.entries_register_read:
            if entry.address < start.address:
                continue
            if entry.address > end.address:
                break
            yield entry
