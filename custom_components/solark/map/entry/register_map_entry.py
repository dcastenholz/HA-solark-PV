"""Base class for all register read map entries."""

from abc import ABC, abstractmethod

from ..._entity_description.sensor_entity_description import SolArkSensorEntityDescription
from .map_entry import MapEntry
from .map_entry_data_type import SensorValueType


class RegisterMapEntry[TSensorValue: SensorValueType](MapEntry[SolArkSensorEntityDescription, TSensorValue], ABC):
    """Base register-based entry class."""

    ENTITY_DESCRIPTION_CLS = SolArkSensorEntityDescription

    address: int
    enabled: bool = False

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

    def unique_id(self, config_name: str) -> str:
        """Return a unique ID for this entry."""
        return f"{config_name}_{self.key}"

    @property
    @abstractmethod
    def register_length(self) -> int:
        """Return the number of Modbus registers to read."""

    def _validate(self) -> None:
        # RegisterEntry must have non-negative address
        if self.address < 0:
            raise ValueError(f"RegisterEntry {self._entity_description.key}: address must be >= 0")

    def get_writable_value(self, new_value: TSensorValue) -> int:
        """Encode a sensor value as an integer for writing to a register."""
        raise NotImplementedError(f"Register entry '{self.key}' does not support writing.")

    def require_sensor_value(self) -> TSensorValue:
        """Return the current sensor value or raise if it is unavailable."""
        value = self.sensor_value

        if value is None:
            raise ValueError(f"Register map entry '{self._entity_description.key}' at address {self.address} has no current sensor value.")

        return value

    def validate_new_value_type(self, new_value: TSensorValue) -> TSensorValue:
        """Validate the type of a new register value."""
        current_value = self.require_sensor_value()

        if isinstance(current_value, bool):
            valid = isinstance(new_value, bool)
        elif isinstance(current_value, int):
            valid = isinstance(new_value, int) and not isinstance(new_value, bool)
        elif isinstance(current_value, float):
            valid = isinstance(new_value, (int, float)) and not isinstance(new_value, bool)
        else:
            valid = isinstance(new_value, type(current_value))

        if not valid:
            raise TypeError(
                f"Register map entry '{self._entity_description.key}' "
                f"at address {self.address} requires a 'new_value' of type "
                f"{type(current_value).__name__}, "
                f"not {type(new_value).__name__}."
            )

        return new_value
