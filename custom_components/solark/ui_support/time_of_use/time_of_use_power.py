"""Time of Use power value model."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Self

from ..helpers.battery_settings import BatterySettings
from ..helpers.require import require_int
from .time_of_use_charge_sell import TimeOfUse_Charge_Sell

if TYPE_CHECKING:
    from .time_of_use_period import TimeOfUse_Period


@dataclass(slots=True)
class TimeOfUse_Power:
    """Represent a validated Time of Use power setting in watts."""

    value: int

    parent: TimeOfUse_Period | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    @property
    def battery_settings(self) -> BatterySettings:
        """Return the battery settings from the parent schedule."""
        if self.parent is None:
            raise RuntimeError("Time of Use power has no parent period.")

        return self.parent.battery_settings

    def __post_init__(self) -> None:
        """Validate the power value and parent reference."""
        if isinstance(self.value, bool) or not isinstance(self.value, int):
            raise TypeError("'value' must be an integer.")

        if self.parent is not None:
            from .time_of_use_period import TimeOfUse_Period  # noqa: PLC0415

            if not isinstance(self.parent, TimeOfUse_Period):
                raise TypeError("'parent' must be a TimeOfUse_Period instance.")

    def validate(self) -> None:
        """Validate the power against the battery specifications."""
        assert self.parent is not None, "Time of Use power has no parent period."

        charge_sell = self.parent.charge_sell

        if charge_sell == TimeOfUse_Charge_Sell.CHARGE_SELL_NONE:
            # TODO - Needs real value
            max_power = 8000
            power_type = "Power"
        elif charge_sell == TimeOfUse_Charge_Sell.CHARGE_SELL_CHARGE:
            max_power = self.battery_settings.max_charge_power
            power_type = "Charging power"
        elif charge_sell == TimeOfUse_Charge_Sell.CHARGE_SELL_SELL:
            max_power = self.battery_settings.max_sell_power
            power_type = "Selling power"
        else:
            raise ValueError(f"Unsupported charge/sell mode: {charge_sell}.")

        if not 0 <= self.value <= max_power:
            raise ValueError(f"{power_type} must be between 0 and {max_power} W.")

    def __int__(self) -> int:
        """Return the power value in watts."""
        return self.value

    def __str__(self) -> str:
        """Return the power value formatted in watts."""
        return f"{self.value} W"

    def serialize(self) -> int:
        """Serialize the power setting."""
        return self.value

    @classmethod
    def deserialize(cls, value: int) -> Self:
        """Deserialize a power setting."""
        return cls(value=require_int("power", value))
