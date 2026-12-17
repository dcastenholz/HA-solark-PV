"""Time of Use period data model."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Self

from ..helpers.battery_settings import BatterySettings
from ..helpers.require import require_float, require_int
from .time_of_use_power import TimeOfUse_Power
from .time_of_use_time import TimeOfUse_Time
from .time_of_use_voltage import TimeOfUse_Voltage

if TYPE_CHECKING:
    from .time_of_use import TimeOfUse


@dataclass(slots=True)
class TimeOfUse_Period:
    """Settings for a single Time of Use period."""

    period: int
    time: TimeOfUse_Time
    power: TimeOfUse_Power
    voltage: TimeOfUse_Voltage
    soc: int
    charge_sell: int

    parent: TimeOfUse | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    @property
    def battery_settings(self) -> BatterySettings:
        """Return the battery settings from the parent schedule."""
        if self.parent is None:
            raise RuntimeError("Time of Use period has no parent schedule.")

        return self.parent.battery_settings

    def __post_init__(self) -> None:
        """Validate period settings and establish parent references."""
        if isinstance(self.period, bool) or not isinstance(self.period, int):
            raise TypeError("'period' must be an integer.")

        if not 1 <= self.period <= 6:
            raise ValueError("Period must be between 1 and 6.")

        if not isinstance(self.time, TimeOfUse_Time):
            raise TypeError("'time' must be a TimeOfUse_Time instance.")

        if not isinstance(self.power, TimeOfUse_Power):
            raise TypeError("'power' must be a TimeOfUse_Power instance.")

        if not isinstance(self.voltage, TimeOfUse_Voltage):
            raise TypeError("'voltage' must be a TimeOfUse_Voltage instance.")

        if isinstance(self.soc, bool) or not isinstance(self.soc, int):
            raise TypeError("'soc' must be an integer.")

        if not 0 <= self.soc <= 100:
            raise ValueError("SOC must be between 0 and 100.")

        if isinstance(self.charge_sell, bool) or not isinstance(self.charge_sell, int):
            raise TypeError("'charge_sell' must be an integer.")

        # TODO: Handle validation for enabling charge and sell simultaneously.
        if self.charge_sell not in (0, 1, 2, 3):
            raise ValueError("Invalid charge/sell setting.")

        if self.parent is not None:
            from .time_of_use import TimeOfUse

            if not isinstance(self.parent, TimeOfUse):
                raise TypeError("'parent' must be a TimeOfUse instance.")

        self.power.parent = self

    def serialize(self) -> dict[str, object]:
        """Serialize the period and its settings."""
        return {
            "period": self.period,
            "time": self.time.serialize(),
            "power": self.power.serialize(),
            "voltage": self.voltage.serialize(),
            "soc": self.soc,
            "charge_sell": self.charge_sell,
        }

    @classmethod
    def deserialize(
        cls,
        data: dict[str, object],
    ) -> Self:
        """Deserialize and validate a period and its nested settings."""
        if not isinstance(data, dict):
            raise TypeError("Time of Use period data must be an object.")

        expected_fields = {
            "period",
            "time",
            "power",
            "voltage",
            "soc",
            "charge_sell",
        }

        if set(data) != expected_fields:
            raise ValueError("Invalid Time of Use period fields.")

        return cls(
            period=require_int("period", data["period"]),
            time=TimeOfUse_Time.deserialize(
                require_int("time", data["time"]),
            ),
            power=TimeOfUse_Power.deserialize(
                require_int("power", data["power"]),
            ),
            voltage=TimeOfUse_Voltage.deserialize(require_float("voltage", data["voltage"])),
            soc=require_int("soc", data["soc"]),
            charge_sell=require_int("charge_sell", data["charge_sell"]),
        )
