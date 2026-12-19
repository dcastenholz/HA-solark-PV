"""Time of Use period data model."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Self

from ...map.entry.register_map_entry import RegisterMapEntry
from ...maps.solark_register_map import SolArkRegisterMap
from ..helpers.battery_settings import BatterySettings
from ..helpers.require import require_float, require_int
from .time_of_use_power import TimeOfUse_Power
from .time_of_use_time import TimeOfUse_Time
from .time_of_use_voltage import TimeOfUse_Voltage

if TYPE_CHECKING:
    from .time_of_use import TimeOfUse


_REGISTER_ENTRIES: tuple[
    tuple[RegisterMapEntry[Any], ...],
    ...,
] = (
    (
        SolArkRegisterMap.TIMEOFUSE_1_TIME,
        SolArkRegisterMap.TIMEOFUSE_1_POWER,
        SolArkRegisterMap.TIMEOFUSE_1_VOLTAGE,
        SolArkRegisterMap.TIMEOFUSE_1_SOC,
        SolArkRegisterMap.TIMEOFUSE_1_CHARGE_SELL,
    ),
    (
        SolArkRegisterMap.TIMEOFUSE_2_TIME,
        SolArkRegisterMap.TIMEOFUSE_2_POWER,
        SolArkRegisterMap.TIMEOFUSE_2_VOLTAGE,
        SolArkRegisterMap.TIMEOFUSE_2_SOC,
        SolArkRegisterMap.TIMEOFUSE_2_CHARGE_SELL,
    ),
    (
        SolArkRegisterMap.TIMEOFUSE_3_TIME,
        SolArkRegisterMap.TIMEOFUSE_3_POWER,
        SolArkRegisterMap.TIMEOFUSE_3_VOLTAGE,
        SolArkRegisterMap.TIMEOFUSE_3_SOC,
        SolArkRegisterMap.TIMEOFUSE_3_CHARGE_SELL,
    ),
    (
        SolArkRegisterMap.TIMEOFUSE_4_TIME,
        SolArkRegisterMap.TIMEOFUSE_4_POWER,
        SolArkRegisterMap.TIMEOFUSE_4_VOLTAGE,
        SolArkRegisterMap.TIMEOFUSE_4_SOC,
        SolArkRegisterMap.TIMEOFUSE_4_CHARGE_SELL,
    ),
    (
        SolArkRegisterMap.TIMEOFUSE_5_TIME,
        SolArkRegisterMap.TIMEOFUSE_5_POWER,
        SolArkRegisterMap.TIMEOFUSE_5_VOLTAGE,
        SolArkRegisterMap.TIMEOFUSE_5_SOC,
        SolArkRegisterMap.TIMEOFUSE_5_CHARGE_SELL,
    ),
    (
        SolArkRegisterMap.TIMEOFUSE_6_TIME,
        SolArkRegisterMap.TIMEOFUSE_6_POWER,
        SolArkRegisterMap.TIMEOFUSE_6_VOLTAGE,
        SolArkRegisterMap.TIMEOFUSE_6_SOC,
        SolArkRegisterMap.TIMEOFUSE_6_CHARGE_SELL,
    ),
)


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

        # TODO: Handle validation for enabling charge and sell simultaneously, i.e. 3 should probably be an error per solark docs.
        if self.charge_sell not in (0, 1, 2):
            raise ValueError("Invalid charge/sell setting.")

        if self.parent is not None:
            from .time_of_use import TimeOfUse  # noqa: PLC0415

            if not isinstance(self.parent, TimeOfUse):
                raise TypeError("'parent' must be a TimeOfUse instance.")

        self.power.parent = self

    def _register_values(self) -> tuple[int, int, float, int, int]:
        """Return the period values in register order."""
        return (
            self.time.serialize(),
            self.power.serialize(),
            self.voltage.serialize(),
            self.soc,
            self.charge_sell,
        )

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
            time=TimeOfUse_Time.deserialize(require_int("time", data["time"])),
            power=TimeOfUse_Power.deserialize(require_int("power", data["power"])),
            voltage=TimeOfUse_Voltage.deserialize(require_float("voltage", data["voltage"])),
            soc=require_int("soc", data["soc"]),
            charge_sell=require_int("charge_sell", data["charge_sell"]),
        )

    @classmethod
    def from_register_map(
        cls,
        period: int,
    ) -> Self:
        """Construct a period from its current register values."""
        if isinstance(period, bool) or not isinstance(period, int):
            raise TypeError("'period' must be an integer.")

        if not 1 <= period <= 6:
            raise ValueError("Period must be between 1 and 6.")

        time_entry, power_entry, voltage_entry, soc_entry, charge_sell_entry = _REGISTER_ENTRIES[period - 1]

        return cls(
            period=period,
            time=TimeOfUse_Time.deserialize(require_int(f"TIMEOFUSE_{period}_TIME", time_entry.sensor_value)),
            power=TimeOfUse_Power.deserialize(require_int(f"TIMEOFUSE_{period}_POWER", power_entry.sensor_value)),
            voltage=TimeOfUse_Voltage.deserialize(require_float(f"TIMEOFUSE_{period}_VOLTAGE", voltage_entry.sensor_value)),
            soc=require_int(f"TIMEOFUSE_{period}_SOC", soc_entry.sensor_value),
            charge_sell=require_int(
                f"TIMEOFUSE_{period}_CHARGE_SELL",
                charge_sell_entry.sensor_value,
            ),
        )

    # TODO - Get rid of unused properties and methods
    def get_register_changes(
        self,
        current: Self,
    ) -> list[tuple[RegisterMapEntry[Any], bool | int | float]]:
        """Return register entries changed from the current period values."""
        if self.period != current.period:
            raise ValueError("Cannot compare different Time of Use periods.")

        changes: list[tuple[RegisterMapEntry[Any], bool | int | float]] = []

        for entry, requested, existing in zip(
            _REGISTER_ENTRIES[self.period - 1],
            self._register_values(),
            current._register_values(),
            strict=True,
        ):
            if requested != existing:
                changes.append((entry, requested))

        return changes

    def get_writable_values(self) -> list[int]:
        """Return the encoded register values for this period."""

        # TODO - Verify that the registers are ordered by register number.
        return [
            entry.get_writable_value(new_value)
            for entry, new_value in zip(
                _REGISTER_ENTRIES[self.period - 1],
                self._register_values(),
                strict=True,
            )
        ]
