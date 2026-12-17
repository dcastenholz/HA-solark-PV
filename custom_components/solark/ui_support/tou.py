"""Time of Use support classes."""

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import asdict, dataclass, field
import math
from typing import Literal

from ..data import SolArkData
from ..map.entry.binary_sensor_map_entry import TimeOfUse_EnabledEntry
from ..map.entry.register_entry import BatteryVoltageEntry, PowerEntry, SOCEntry, TimeOfUse_ChargeSellEntry, TimeOfUse_TimeEntry
from ..maps.solark_register_map import SolArkRegisterMap
from ..maps.solark_sensor_map import BatteryMeasurementModeEntry, SolArkSensorMap

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class TimeOfUsePeriod:
    """Register definitions for a single Time of Use period."""

    period: int
    time: TimeOfUse_TimeEntry
    power: PowerEntry
    voltage: BatteryVoltageEntry
    soc: SOCEntry
    charge_sell: TimeOfUse_ChargeSellEntry


@dataclass(slots=True)
class TimeOfUsePeriodValues:
    """Values for a single Time of Use period."""

    time: int | None = None
    power: int | None = None
    voltage: float | None = None
    soc: float | None = None
    charge_sell: int | None = None


@dataclass(slots=True)
class TimeOfUseValues:
    """A complete set of Time of Use configuration values."""

    enabled: bool | None = None
    battery_measurement_mode: int | None = None
    periods: list[TimeOfUsePeriodValues] = field(default_factory=lambda: [TimeOfUsePeriodValues() for _ in range(6)])

    @classmethod
    def from_message(cls, message: Mapping[str, object]) -> TimeOfUseValues:
        """Create TOU values from an untrusted WebSocket message."""

        def require_int(value: object, field_name: str) -> int:
            """Validate an integer value, explicitly rejecting bool."""
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"'{field_name}' must be an integer.")

            return value

        def require_time_int(value: object, period: int) -> int:
            """Validate a TOU time in HHMM format."""
            time = require_int(value, f"period {period} time")

            if time < 0 or time % 100 >= 60 or time // 100 > 23:
                raise ValueError(f"Invalid starting time in TOU period {period}.")

            return time

        def require_float(value: object, field_name: str) -> float:
            """Validate a finite numeric value and return it as a float."""
            if not isinstance(value, int | float) or isinstance(value, bool) or not math.isfinite(value):
                raise ValueError(f"'{field_name}' must be a finite number.")

            return float(value)

        if not isinstance(message, Mapping):
            raise ValueError("Invalid TOU message.")

        allowed_fields = {
            "periods",
            "enabled",
            "battery_measurement_mode",
        }

        if set(message) - allowed_fields:
            raise ValueError("Unexpected fields in TOU message.")

        periods = message.get("periods")

        if not isinstance(periods, list) or len(periods) != 6:
            raise ValueError("Exactly six TOU periods must be submitted.")

        parsed_periods: list[TimeOfUsePeriodValues] = []

        period_fields = {
            "period",
            "time",
            "power",
            "voltage",
            "soc",
            "charge_sell",
        }

        for expected_period, period in enumerate(periods, start=1):
            if not isinstance(period, Mapping):
                raise ValueError(f"Invalid TOU period {expected_period}.")  # noqa: TRY004

            if set(period) != period_fields:
                raise ValueError(f"Invalid fields in TOU period {expected_period}.")

            period_number = require_int(
                period["period"],
                f"period {expected_period} number",
            )

            if period_number != expected_period:
                raise ValueError("TOU periods must be submitted in order from 1 to 6.")

            time = require_time_int(period["time"], expected_period)
            power = require_int(period["power"], f"period {expected_period} power")
            voltage = require_float(period["voltage"], f"period {expected_period} voltage")
            soc = require_int(period["soc"], f"period {expected_period} SOC")
            charge_sell = require_int(period["charge_sell"], f"period {expected_period} charge_sell")

            if power < 0 or power > 65535:
                raise ValueError(f"Invalid power in TOU period {expected_period}.")

            if not 0 <= soc <= 100:
                raise ValueError(f"Invalid SOC in TOU period {expected_period}.")

            if not 0 <= charge_sell <= 3:
                raise ValueError(f"Invalid charge/sell setting in TOU period {expected_period}.")

            parsed_periods.append(
                TimeOfUsePeriodValues(
                    time=time,
                    power=power,
                    voltage=voltage,
                    soc=soc,
                    charge_sell=charge_sell,
                )
            )

        enabled = message.get("enabled")
        if "enabled" in message and not isinstance(enabled, bool):
            raise ValueError("Invalid TOU enabled setting.")

        battery_measurement_mode = message.get("battery_measurement_mode")

        if "battery_measurement_mode" in message:
            battery_measurement_mode = require_int(
                battery_measurement_mode,
                "battery_measurement_mode",
            )

            if battery_measurement_mode not in (0, 1, 2):
                raise ValueError("Invalid battery measurement mode.")

        return cls(
            enabled=enabled,
            battery_measurement_mode=battery_measurement_mode,
            periods=parsed_periods,
        )


# ---------------------------------------------------------------------------
# Time of Use configuration
# ---------------------------------------------------------------------------


class TimeOfUse:
    """Manage current and draft Time of Use configuration."""

    def __init__(self, runtime_data: SolArkData) -> None:
        """Initialize the Time of Use configuration."""

        self._runtime_data = runtime_data

        # Register definitions
        self.enabled: TimeOfUse_EnabledEntry = SolArkSensorMap.TIMEOFUSE_ENABLED
        self.battery_measurement_mode: BatteryMeasurementModeEntry = SolArkSensorMap.BATT_MEASURE_MODE

        self.registers: list[TimeOfUsePeriod] = [
            TimeOfUsePeriod(
                period=1,
                time=SolArkRegisterMap.TIMEOFUSE_1_TIME,
                power=SolArkRegisterMap.TIMEOFUSE_1_POWER,
                voltage=SolArkRegisterMap.TIMEOFUSE_1_VOLTAGE,
                soc=SolArkRegisterMap.TIMEOFUSE_1_SOC,
                charge_sell=SolArkRegisterMap.TIMEOFUSE_1_CHARGE_SELL,
            ),
            TimeOfUsePeriod(
                period=2,
                time=SolArkRegisterMap.TIMEOFUSE_2_TIME,
                power=SolArkRegisterMap.TIMEOFUSE_2_POWER,
                voltage=SolArkRegisterMap.TIMEOFUSE_2_VOLTAGE,
                soc=SolArkRegisterMap.TIMEOFUSE_2_SOC,
                charge_sell=SolArkRegisterMap.TIMEOFUSE_2_CHARGE_SELL,
            ),
            TimeOfUsePeriod(
                period=3,
                time=SolArkRegisterMap.TIMEOFUSE_3_TIME,
                power=SolArkRegisterMap.TIMEOFUSE_3_POWER,
                voltage=SolArkRegisterMap.TIMEOFUSE_3_VOLTAGE,
                soc=SolArkRegisterMap.TIMEOFUSE_3_SOC,
                charge_sell=SolArkRegisterMap.TIMEOFUSE_3_CHARGE_SELL,
            ),
            TimeOfUsePeriod(
                period=4,
                time=SolArkRegisterMap.TIMEOFUSE_4_TIME,
                power=SolArkRegisterMap.TIMEOFUSE_4_POWER,
                voltage=SolArkRegisterMap.TIMEOFUSE_4_VOLTAGE,
                soc=SolArkRegisterMap.TIMEOFUSE_4_SOC,
                charge_sell=SolArkRegisterMap.TIMEOFUSE_4_CHARGE_SELL,
            ),
            TimeOfUsePeriod(
                period=5,
                time=SolArkRegisterMap.TIMEOFUSE_5_TIME,
                power=SolArkRegisterMap.TIMEOFUSE_5_POWER,
                voltage=SolArkRegisterMap.TIMEOFUSE_5_VOLTAGE,
                soc=SolArkRegisterMap.TIMEOFUSE_5_SOC,
                charge_sell=SolArkRegisterMap.TIMEOFUSE_5_CHARGE_SELL,
            ),
            TimeOfUsePeriod(
                period=6,
                time=SolArkRegisterMap.TIMEOFUSE_6_TIME,
                power=SolArkRegisterMap.TIMEOFUSE_6_POWER,
                voltage=SolArkRegisterMap.TIMEOFUSE_6_VOLTAGE,
                soc=SolArkRegisterMap.TIMEOFUSE_6_SOC,
                charge_sell=SolArkRegisterMap.TIMEOFUSE_6_CHARGE_SELL,
            ),
        ]

        # Current inverter configuration and editable draft
        self.current = TimeOfUseValues()
        self.draft = deepcopy(self.current)

        self.is_saving = False

    # -----------------------------------------------------------------------
    # State properties
    # -----------------------------------------------------------------------

    @property
    def is_dirty(self) -> bool:
        """Return whether the draft differs from the current configuration."""
        return self.draft != self.current

    # -----------------------------------------------------------------------
    # Draft management
    # -----------------------------------------------------------------------

    def update_draft(
        self,
        period: int,
        field_name: Literal[
            "time",
            "power",
            "voltage",
            "soc",
            "charge_sell",
        ],
        value: float | None,
    ) -> None:
        """Update a value in the draft configuration."""

        if not 1 <= period <= 6:
            raise ValueError(f"Invalid TOU period: {period}")

        setattr(
            self.draft.periods[period - 1],
            field_name,
            value,
        )

    def update_draft_setting(
        self,
        field_name: Literal[
            "enabled",
            "battery_measurement_mode",
        ],
        value: bool | int | None,
    ) -> None:
        """Update a top-level draft setting."""

        setattr(self.draft, field_name, value)

    def reset_draft(self) -> None:
        """Discard draft changes and restore current values."""
        self.draft = deepcopy(self.current)

    # -----------------------------------------------------------------------
    # Current configuration management
    # -----------------------------------------------------------------------

    def set_current(self, values: TimeOfUseValues) -> None:
        """Update current values after reading the inverter."""

        if len(values.periods) != 6:
            raise ValueError("Time of Use configuration must contain six periods")

        self.current = deepcopy(values)
        self.reset_draft()

    def mark_saved(self, values: TimeOfUseValues) -> None:
        """Update current values after a successful save and verification."""
        self.set_current(values)

    def refresh_current_from_registers(self) -> None:
        """Update current TOU values from the register and sensor maps."""

        values = TimeOfUseValues(
            enabled=self.enabled.sensor_value,
            battery_measurement_mode=self.battery_measurement_mode.sensor_value,
            periods=[
                TimeOfUsePeriodValues(
                    time=period.time.sensor_value,
                    power=period.power.sensor_value,
                    voltage=period.voltage.sensor_value,
                    soc=period.soc.sensor_value,
                    charge_sell=period.charge_sell.sensor_value,
                )
                for period in self.registers
            ],
        )

        self.set_current(values)

    # -----------------------------------------------------------------------
    # Frontend serialization
    # -----------------------------------------------------------------------

    def to_dict(self) -> dict:
        """Return the Time of Use configuration for the frontend."""

        return {
            "current": asdict(self.current),
            "draft": asdict(self.draft),
            "is_dirty": self.is_dirty,
            "is_saving": self.is_saving,
        }

    # -----------------------------------------------------------------------
    # Frontend de-serialization
    # -----------------------------------------------------------------------

    def update_draft_from_message(
        self,
        message: Mapping[str, object],
    ) -> None:
        """Validate and apply a WebSocket TOU update to the draft."""

        values = TimeOfUseValues.from_message(message)

        # All validation has completed before modifying the draft.
        for period_number, period in enumerate(values.periods, start=1):
            self.update_draft(
                period_number,
                "time",
                period.time,
            )
            self.update_draft(
                period_number,
                "power",
                period.power,
            )
            self.update_draft(
                period_number,
                "voltage",
                period.voltage,
            )
            self.update_draft(
                period_number,
                "soc",
                period.soc,
            )
            self.update_draft(
                period_number,
                "charge_sell",
                period.charge_sell,
            )

        if values.enabled is not None:
            self.update_draft_setting("enabled", values.enabled)

        if values.battery_measurement_mode is not None:
            self.update_draft_setting(
                "battery_measurement_mode",
                values.battery_measurement_mode,
            )
