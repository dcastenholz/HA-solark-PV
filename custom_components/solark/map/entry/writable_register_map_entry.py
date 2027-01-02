"""Provides register-writing functionality."""

from typing import TYPE_CHECKING

from .map_entry_data_type import SensorValueType
from .register_values import RegisterValues

if TYPE_CHECKING:
    from ...data import SolArkData
    from ..entry.register_map_entry import RegisterMapEntry


class RegisterMapEntryWriter[TSensorValue: SensorValueType]:
    """Validate and encode values for writing to a register map entry."""

    def __init__(
        self,
        entry: RegisterMapEntry[TSensorValue],
    ) -> None:
        """Initialize the writer for a register map entry."""
        self.entry = entry

    def _validate_new_value_same_as_sensor_type(
        self,
        new_value: TSensorValue,
        current_value: TSensorValue,
    ) -> None:
        """Validate that the new value matches the current sensor value type."""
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
                f"Register map entry '{self.entry.key}' at address "
                f"{self.entry.address} requires a new value of type "
                f"'{type(current_value).__name__}', not "
                f"'{type(new_value).__name__}'."
            )

    def _validate_encoded_values_length(
        self,
        register_values: list[int],
    ) -> None:
        """Validate the number of encoded register values."""
        if len(register_values) != self.entry.register_length:
            raise ValueError(
                f"Register map entry '{self.entry.key}' at address "
                f"{self.entry.address} requires {self.entry.register_length} "
                f"register values, but {len(register_values)} were returned."
            )

    def get_writable_register_values(
        self,
        new_value: TSensorValue,
        runtime_data: SolArkData,
    ) -> RegisterValues[RegisterMapEntry[TSensorValue]]:
        """Validate and encode a new sensor value for register writing."""
        current_value = self.entry.require_sensor_value(runtime_data)

        self._validate_new_value_same_as_sensor_type(new_value, current_value)

        encoded_values = self.entry.encode_and_validate_sensor_value_to_register_values(new_value, runtime_data)

        self._validate_encoded_values_length(encoded_values)

        return RegisterValues(
            entry=self.entry,
            values=encoded_values,
        )
