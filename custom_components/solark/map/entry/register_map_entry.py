"""Base class for all register read map entries."""

from abc import ABC, abstractmethod

from ..._entity_description.sensor_entity_description import SolArkSensorEntityDescription
from .map_entry import MapEntry
from .map_entry_data_type import SensorValueType
from .register_values import RegisterValues
from .writable_register_map_entry import RegisterMapEntryWriter


class RegisterMapEntry[TSensorValue: SensorValueType](
    MapEntry[SolArkSensorEntityDescription, TSensorValue],
    ABC,
):
    """Base class for all register read map entries."""

    ENTITY_DESCRIPTION_CLS = SolArkSensorEntityDescription

    address: int
    enabled: bool = False
    writable: bool = False
    writer: RegisterMapEntryWriter[TSensorValue] | None = None

    def __init__(
        self,
        address: int,
        key: str,
        name: str,
        **kwargs,
    ) -> None:
        """Initialize a register-backed entry."""
        super().__init__(key, name, **kwargs)

        self.address = address
        self.writable = self.opts.get("writable", False)

        if self.writable:
            self.writer = RegisterMapEntryWriter(self)

    def unique_id(self, config_name: str) -> str:
        """Return a unique ID for this entry."""
        return f"{config_name}_{self.key}"

    @property
    @abstractmethod
    def register_length(self) -> int:
        """Return the number of Modbus registers to read."""

    def require_sensor_value(self) -> TSensorValue:
        """Return the current sensor value or raise if it is unavailable."""
        value = self.sensor_value

        if value is None:
            raise ValueError(f"Register map entry '{self.key}' at address {self.address} has no current sensor value.")

        return value

    # def get_register_value(self, new_value: TSensorValue) -> RegisterValues:
    #     """Return a single encoded register address/value pair."""
    #     register_values = self.get_register_values(new_value)

    #     if len(register_values.values) != 1:
    #         raise ValueError(
    #             f"Register map entry '{self.key}' at address "
    #             f"{self.address} contains {len(register_values.values)} registers. "
    #             f"Use {type(self).__name__}."
    #             f"{self.get_register_values.__name__}() instead."
    #         )

    #     return register_values[0]

    def get_register_values(self, new_value: TSensorValue) -> RegisterValues:
        """Return encoded register address/value pairs."""
        if self.writer is None:
            raise ValueError(
                f"Cannot encode a value for register map entry "
                f"'{self.key}' ({type(self).__name__}) at address "
                f"{self.address}: the entry is not writable."
            )

        return self.writer.get_register_values(new_value)

    # ----------------------------
    # Implement for all writable register map entries.
    # ----------------------------
    def encode_sensor_value_to_register_values(self, value: TSensorValue) -> list[int]:
        """Encode a sensor value as one or more Modbus register values."""
        raise NotImplementedError(
            f"{type(self).__name__}."
            f"{self.encode_sensor_value_to_register_values.__name__}() "
            f"must be implemented for register map entry '{self.key}' "
            f"at address {self.address}."
        )

    def validate_encoded_values(self, values: list[int]) -> None:
        """Validate encoded register values before writing."""
        raise NotImplementedError(
            f"{type(self).__name__}."
            f"{self.validate_encoded_values.__name__}() "
            f"must be implemented for register map entry '{self.key}' "
            f"at address {self.address}."
        )
