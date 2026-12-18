"""Time of Use schedule data model."""

from dataclasses import dataclass
from typing import Self, cast

from ...data import SolArkData
from ..helpers.battery_settings import BatterySettings
from ..helpers.require import require_bool, require_float
from .time_of_use_period import TimeOfUse_Period

TimeOfUsePeriods = tuple[
    TimeOfUse_Period,
    TimeOfUse_Period,
    TimeOfUse_Period,
    TimeOfUse_Period,
    TimeOfUse_Period,
    TimeOfUse_Period,
]


@dataclass(slots=True)
class TimeOfUse:
    """Represent the complete Time of Use schedule."""

    periods: TimeOfUsePeriods

    enabled: bool

    monday_enabled: bool
    tuesday_enabled: bool
    wednesday_enabled: bool
    thursday_enabled: bool
    friday_enabled: bool
    saturday_enabled: bool
    sunday_enabled: bool

    battery_settings: BatterySettings

    def __post_init__(self) -> None:
        """Validate the Time of Use schedule and establish parent references."""
        if not isinstance(self.battery_settings, BatterySettings):
            raise TypeError("'battery_settings' must be a BatterySettings instance.")

        if not isinstance(self.periods, tuple):
            raise TypeError("'periods' must be a tuple.")

        if len(self.periods) != 6:
            raise ValueError("Time of Use must contain exactly six periods.")

        for index, period in enumerate(self.periods, start=1):
            if not isinstance(period, TimeOfUse_Period):
                raise TypeError(f"Period {index} must be a TimeOfUse_Period instance.")

            if period.period != index:
                raise ValueError(f"Expected period {index}, received period {period.period}.")

        boolean_fields = {
            "enabled": self.enabled,
            "monday_enabled": self.monday_enabled,
            "tuesday_enabled": self.tuesday_enabled,
            "wednesday_enabled": self.wednesday_enabled,
            "thursday_enabled": self.thursday_enabled,
            "friday_enabled": self.friday_enabled,
            "saturday_enabled": self.saturday_enabled,
            "sunday_enabled": self.sunday_enabled,
        }

        for name, value in boolean_fields.items():
            if not isinstance(value, bool):
                raise TypeError(f"'{name}' must be a boolean.")

        # Establish parent references before validating dependent values.
        for period in self.periods:
            period.parent = self

        # Validate power against the schedule's battery specifications.
        for period in self.periods:
            period.power.validate()

    @property
    def enabled_days(self) -> tuple[str, ...]:
        """Return the names of the enabled days."""
        return tuple(
            day
            for day, enabled in (
                ("monday", self.monday_enabled),
                ("tuesday", self.tuesday_enabled),
                ("wednesday", self.wednesday_enabled),
                ("thursday", self.thursday_enabled),
                ("friday", self.friday_enabled),
                ("saturday", self.saturday_enabled),
                ("sunday", self.sunday_enabled),
            )
            if enabled
        )

    def serialize(self) -> dict[str, object]:
        """Serialize Time of Use settings."""
        return {
            "enabled": self.enabled,
            "monday_enabled": self.monday_enabled,
            "tuesday_enabled": self.tuesday_enabled,
            "wednesday_enabled": self.wednesday_enabled,
            "thursday_enabled": self.thursday_enabled,
            "friday_enabled": self.friday_enabled,
            "saturday_enabled": self.saturday_enabled,
            "sunday_enabled": self.sunday_enabled,
            "battery_settings": self.battery_settings.serialize(),
            "periods": [period.serialize() for period in self.periods],
        }

    @classmethod
    def deserialize(cls, message: dict[str, object]) -> Self:
        """Deserialize and validate Time of Use settings."""
        if not isinstance(message, dict):
            raise TypeError("Time of Use data must be an object.")

        expected_fields = {
            "enabled",
            "monday_enabled",
            "tuesday_enabled",
            "wednesday_enabled",
            "thursday_enabled",
            "friday_enabled",
            "saturday_enabled",
            "sunday_enabled",
            "battery_settings",
            "periods",
        }

        if set(message) != expected_fields:
            raise ValueError("Invalid Time of Use fields.")

        battery_data = message["battery_settings"]

        if not isinstance(battery_data, dict):
            raise TypeError("'battery_settings' must be an object.")

        battery_settings = BatterySettings.deserialize(battery_data)

        periods_data = message["periods"]

        if not isinstance(periods_data, list):
            raise TypeError("'periods' must be a list.")

        if len(periods_data) != 6:
            raise ValueError("Time of Use must contain exactly six periods.")

        if not all(isinstance(period, dict) for period in periods_data):
            raise TypeError("Each period must be an object.")

        periods = tuple(TimeOfUse_Period.deserialize(period) for period in periods_data)

        if len(periods) != 6:
            raise ValueError("Time of Use must contain exactly six periods.")

        periods = cast(
            TimeOfUsePeriods,
            tuple(TimeOfUse_Period.deserialize(period) for period in periods_data),
        )

        return cls(
            periods=periods,
            enabled=require_bool("enabled", message["enabled"]),
            monday_enabled=require_bool("monday_enabled", message["monday_enabled"]),
            tuesday_enabled=require_bool("tuesday_enabled", message["tuesday_enabled"]),
            wednesday_enabled=require_bool("wednesday_enabled", message["wednesday_enabled"]),
            thursday_enabled=require_bool("thursday_enabled", message["thursday_enabled"]),
            friday_enabled=require_bool("friday_enabled", message["friday_enabled"]),
            saturday_enabled=require_bool("saturday_enabled", message["saturday_enabled"]),
            sunday_enabled=require_bool("sunday_enabled", message["sunday_enabled"]),
            battery_settings=battery_settings,
        )

    @classmethod
    def from_register_map(
        cls,
        runtime_data: SolArkData,
    ) -> Self:
        """Construct the Time of Use schedule from the current sensor and register values."""
        from ...maps.solark_sensor_map import SolArkSensorMap
        from ..helpers.require import require_int
        from .time_of_use_power import TimeOfUse_Power
        from .time_of_use_time import TimeOfUse_Time
        from .time_of_use_voltage import TimeOfUse_Voltage

        register_map = runtime_data.register_map

        periods = cast(
            TimeOfUsePeriods,
            tuple(
                TimeOfUse_Period(
                    period=period,
                    time=TimeOfUse_Time.deserialize(
                        require_int(
                            f"TIMEOFUSE_{period}_TIME",
                            getattr(register_map, f"TIMEOFUSE_{period}_TIME").sensor_value,
                        )
                    ),
                    power=TimeOfUse_Power.deserialize(
                        require_int(
                            f"TIMEOFUSE_{period}_POWER",
                            getattr(register_map, f"TIMEOFUSE_{period}_POWER").sensor_value,
                        )
                    ),
                    voltage=TimeOfUse_Voltage.deserialize(
                        require_float(
                            f"TIMEOFUSE_{period}_VOLTAGE",
                            getattr(register_map, f"TIMEOFUSE_{period}_VOLTAGE").sensor_value,
                        )
                    ),
                    soc=require_int(
                        f"TIMEOFUSE_{period}_SOC",
                        getattr(register_map, f"TIMEOFUSE_{period}_SOC").sensor_value,
                    ),
                    charge_sell=require_int(
                        f"TIMEOFUSE_{period}_CHARGE_SELL",
                        getattr(register_map, f"TIMEOFUSE_{period}_CHARGE_SELL").sensor_value,
                    ),
                )
                for period in range(1, 7)
            ),
        )

        return cls(
            periods=periods,
            enabled=require_bool("enabled", SolArkSensorMap.TIMEOFUSE_ENABLED.sensor_value),
            monday_enabled=require_bool("monday_enabled", SolArkSensorMap.TIMEOFUSE_ENABLED_MONDAY.sensor_value),
            tuesday_enabled=require_bool("tuesday_enabled", SolArkSensorMap.TIMEOFUSE_ENABLED_TUESDAY.sensor_value),
            wednesday_enabled=require_bool("wednesday_enabled", SolArkSensorMap.TIMEOFUSE_ENABLED_WEDNESDAY.sensor_value),
            thursday_enabled=require_bool("thursday_enabled", SolArkSensorMap.TIMEOFUSE_ENABLED_THURSDAY.sensor_value),
            friday_enabled=require_bool("friday_enabled", SolArkSensorMap.TIMEOFUSE_ENABLED_FRIDAY.sensor_value),
            saturday_enabled=require_bool("saturday_enabled", SolArkSensorMap.TIMEOFUSE_ENABLED_SATURDAY.sensor_value),
            sunday_enabled=require_bool("sunday_enabled", SolArkSensorMap.TIMEOFUSE_ENABLED_SUNDAY.sensor_value),
            battery_settings=BatterySettings.from_register_map(),
        )
