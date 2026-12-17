"""Time of Use voltage value model."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from math import isfinite
from typing import Self


@dataclass(frozen=True, slots=True)
class TimeOfUse_Voltage:
    """Represent a validated Time of Use voltage in volts."""

    value: float

    def __post_init__(self) -> None:
        """Validate the voltage value."""
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise TypeError("Voltage must be numeric.")

        if not isfinite(self.value):
            raise ValueError("Voltage must be finite.")

        if not 0 <= self.value <= 63:
            raise ValueError("Voltage must be between 0 and 63.00 volts.")

        try:
            scaled_value = Decimal(str(self.value)) * 100
        except InvalidOperation as err:
            raise ValueError("Invalid voltage value.") from err

        if scaled_value != scaled_value.to_integral_value():
            raise ValueError("Voltage must have at most two decimal places.")

    def to_register_value(self) -> int:
        """Return the voltage in its raw Modbus register representation."""
        return int(Decimal(str(self.value)) * 100)

    def __float__(self) -> float:
        """Return the voltage in volts."""
        return self.value

    def __str__(self) -> str:
        """Return the voltage formatted to two decimal places."""
        return f"{self.value:.2f}"

    def serialize(self) -> float:
        """Serialize the voltage in volts."""
        return self.value

    @classmethod
    def deserialize(cls, value: float) -> Self:
        """Deserialize a voltage value in volts."""
        return cls(value)
