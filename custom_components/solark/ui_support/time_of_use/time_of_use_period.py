"""Time of Use period data model."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Self

from ...data import SolArkData
from ...map.entry.register_entry import (
    TimeOfUse_ChargeSellEntry,
    TimeOfUse_PowerEntry,
    TimeOfUse_SOC,
    TimeOfUse_TimeEntry,
    TimeOfUse_VoltageEntry,
)
from ...map.entry.register_values import RegisterValues
from ...maps.solark_register_map import SolArkRegisterMap
from ..helpers.battery_settings import BatterySettings
from ..helpers.require import require_float, require_int
from .time_of_use_charge_sell import TimeOfUse_Charge_Sell
from .time_of_use_power import TimeOfUse_Power
from .time_of_use_time import TimeOfUse_Time
from .time_of_use_voltage import TimeOfUse_Voltage

if TYPE_CHECKING:
    from .time_of_use import TimeOfUse


class TimeOfUse_PeriodRegisterEntries:
    """Register entries for a single Time of Use period."""

    __slots__ = ("charge_sell", "power", "soc", "time", "voltage")

    def __init__(
        self,
        time: TimeOfUse_TimeEntry,
        power: TimeOfUse_PowerEntry,
        voltage: TimeOfUse_VoltageEntry,
        soc: TimeOfUse_SOC,
        charge_sell: TimeOfUse_ChargeSellEntry,
    ) -> None:
        """Initialize register entries for a period."""
        self.time = time
        self.power = power
        self.voltage = voltage
        self.soc = soc
        self.charge_sell = charge_sell


class TimeOfUse_RegisterEntries:
    """Register entries for all six Time of Use periods."""

    __slots__ = ("_entries",)

    def __init__(self) -> None:
        """Initialize the register entries for all periods."""
        self._entries: tuple[TimeOfUse_PeriodRegisterEntries, ...] = (
            TimeOfUse_PeriodRegisterEntries(
                SolArkRegisterMap.TIMEOFUSE_1_TIME,
                SolArkRegisterMap.TIMEOFUSE_1_POWER,
                SolArkRegisterMap.TIMEOFUSE_1_VOLTAGE,
                SolArkRegisterMap.TIMEOFUSE_1_SOC,
                SolArkRegisterMap.TIMEOFUSE_1_CHARGE_SELL,
            ),
            TimeOfUse_PeriodRegisterEntries(
                SolArkRegisterMap.TIMEOFUSE_2_TIME,
                SolArkRegisterMap.TIMEOFUSE_2_POWER,
                SolArkRegisterMap.TIMEOFUSE_2_VOLTAGE,
                SolArkRegisterMap.TIMEOFUSE_2_SOC,
                SolArkRegisterMap.TIMEOFUSE_2_CHARGE_SELL,
            ),
            TimeOfUse_PeriodRegisterEntries(
                SolArkRegisterMap.TIMEOFUSE_3_TIME,
                SolArkRegisterMap.TIMEOFUSE_3_POWER,
                SolArkRegisterMap.TIMEOFUSE_3_VOLTAGE,
                SolArkRegisterMap.TIMEOFUSE_3_SOC,
                SolArkRegisterMap.TIMEOFUSE_3_CHARGE_SELL,
            ),
            TimeOfUse_PeriodRegisterEntries(
                SolArkRegisterMap.TIMEOFUSE_4_TIME,
                SolArkRegisterMap.TIMEOFUSE_4_POWER,
                SolArkRegisterMap.TIMEOFUSE_4_VOLTAGE,
                SolArkRegisterMap.TIMEOFUSE_4_SOC,
                SolArkRegisterMap.TIMEOFUSE_4_CHARGE_SELL,
            ),
            TimeOfUse_PeriodRegisterEntries(
                SolArkRegisterMap.TIMEOFUSE_5_TIME,
                SolArkRegisterMap.TIMEOFUSE_5_POWER,
                SolArkRegisterMap.TIMEOFUSE_5_VOLTAGE,
                SolArkRegisterMap.TIMEOFUSE_5_SOC,
                SolArkRegisterMap.TIMEOFUSE_5_CHARGE_SELL,
            ),
            TimeOfUse_PeriodRegisterEntries(
                SolArkRegisterMap.TIMEOFUSE_6_TIME,
                SolArkRegisterMap.TIMEOFUSE_6_POWER,
                SolArkRegisterMap.TIMEOFUSE_6_VOLTAGE,
                SolArkRegisterMap.TIMEOFUSE_6_SOC,
                SolArkRegisterMap.TIMEOFUSE_6_CHARGE_SELL,
            ),
        )

    def __getitem__(self, period: int) -> TimeOfUse_PeriodRegisterEntries:
        """Return register entries for a 1-based period index."""
        if isinstance(period, bool) or not isinstance(period, int):
            raise TypeError("Period index must be an integer.")

        if not 1 <= period <= len(self._entries):
            raise IndexError("Period index must be between 1 and 6.")

        return self._entries[period - 1]


_REGISTER_ENTRIES = TimeOfUse_RegisterEntries()


@dataclass(slots=True)
class TimeOfUse_Period:
    """Settings for a single Time of Use period."""

    period: int
    time: TimeOfUse_Time
    power: TimeOfUse_Power
    voltage: TimeOfUse_Voltage
    soc: int  # TODO - Add TimeOfUse_ChargeSell class usage.
    charge_sell: int

    parent: TimeOfUse | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    def __post_init__(self) -> None:
        """Validate period settings and establish parent references."""

        # TODO - Move all validation to the Time of Use classes of use existing register amp entry class validation.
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
        if self.charge_sell not in (
            TimeOfUse_Charge_Sell.CHARGE_SELL_NONE,
            TimeOfUse_Charge_Sell.CHARGE_SELL_CHARGE,
            TimeOfUse_Charge_Sell.CHARGE_SELL_SELL,
        ):
            raise ValueError("Invalid charge/sell setting.")

        if self.parent is not None:
            from .time_of_use import TimeOfUse  # noqa: PLC0415

            if not isinstance(self.parent, TimeOfUse):
                raise TypeError("'parent' must be a TimeOfUse instance.")

        self.power.parent = self

    @property
    def battery_settings(self) -> BatterySettings:
        """Return the battery settings from the parent schedule."""
        if self.parent is None:
            raise RuntimeError("Time of Use period has no parent schedule.")

        return self.parent.battery_settings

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
    def from_register_map(cls, runtime_data: SolArkData, period: int) -> Self:
        """Construct a period from its current register values."""
        entries = _REGISTER_ENTRIES[period]

        return cls(
            period=period,
            time=TimeOfUse_Time.deserialize(require_int(f"TIMEOFUSE_{period}_TIME", runtime_data.get_map_value(entries.time))),
            power=TimeOfUse_Power.deserialize(require_int(f"TIMEOFUSE_{period}_POWER", runtime_data.get_map_value(entries.power))),
            voltage=TimeOfUse_Voltage.deserialize(
                require_float(f"TIMEOFUSE_{period}_VOLTAGE", runtime_data.get_map_value(entries.voltage))
            ),
            soc=require_int(f"TIMEOFUSE_{period}_SOC", runtime_data.get_map_value(entries.soc)),
            charge_sell=require_int(f"TIMEOFUSE_{period}_CHARGE_SELL", runtime_data.get_map_value(entries.charge_sell)),
        )

    def get_writable_register_values(self, runtime_data: SolArkData) -> list[RegisterValues[Any]]:
        """Return encoded register values for all period entries."""
        entries = _REGISTER_ENTRIES[self.period]

        return [
            entries.time.get_writable_register_values(self.time.serialize(), runtime_data),
            entries.power.get_writable_register_values(self.power.serialize(), runtime_data),
            entries.voltage.get_writable_register_values(self.voltage.serialize(), runtime_data),
            entries.soc.get_writable_register_values(self.soc, runtime_data),
            entries.charge_sell.get_writable_register_values(self.charge_sell, runtime_data),
        ]
