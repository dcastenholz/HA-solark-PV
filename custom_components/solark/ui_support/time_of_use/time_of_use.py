"""Time of Use schedule data model."""

from dataclasses import dataclass
import logging
from typing import Self, cast

from custom_components.solark.map.entry.register_values import RegisterValues

from ..._dev._dev_options import DEV_WRITING_TO_REGISTERS_ALLOWED
from ...coordinator.coordinator import SolArkCoordinator
from ...maps.solark_register_map import SolArkRegisterMap
from ..helpers.battery_settings import BatterySettings
from .time_of_use_enabled import TimeOfUse_Enabled
from .time_of_use_period import TimeOfUse_Period

TimeOfUsePeriods = tuple[
    TimeOfUse_Period,
    TimeOfUse_Period,
    TimeOfUse_Period,
    TimeOfUse_Period,
    TimeOfUse_Period,
    TimeOfUse_Period,
]

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class TimeOfUse:
    """Represent the complete Time of Use schedule."""

    periods: TimeOfUsePeriods
    enabled: TimeOfUse_Enabled
    battery_settings: BatterySettings

    def __post_init__(self) -> None:
        """Validate the schedule and establish period parent references."""
        if not isinstance(self.battery_settings, BatterySettings):
            raise TypeError("'battery_settings' must be a BatterySettings instance.")

        if not isinstance(self.enabled, TimeOfUse_Enabled):
            raise TypeError("'enabled' must be a TimeOfUse_Enabled instance.")

        if not isinstance(self.periods, tuple):
            raise TypeError("'periods' must be a tuple.")

        if len(self.periods) != 6:
            raise ValueError("Time of Use must contain exactly six periods.")

        for index, period in enumerate(self.periods, start=1):
            if not isinstance(period, TimeOfUse_Period):
                raise TypeError(f"Period {index} must be a TimeOfUse_Period instance.")

            if period.period != index:
                raise ValueError(f"Expected period {index}, received period {period.period}.")

        # Establish parent references before validating dependent values.
        for period in self.periods:
            period.parent = self

        # Validate power against the schedule's battery specifications.
        for period in self.periods:
            period.power.validate()

    @property
    def enabled_days(self) -> tuple[str, ...]:
        """Return the names of the enabled weekdays."""
        return self.enabled.enabled_days

    def serialize(self) -> dict[str, object]:
        """Serialize the complete Time of Use schedule."""
        return {
            "enabled": self.enabled.serialize(),
            "battery_settings": self.battery_settings.serialize(),
            "periods": [period.serialize() for period in self.periods],
        }

    @classmethod
    def deserialize(cls, message: dict[str, object]) -> Self:
        """Deserialize and validate the complete Time of Use schedule."""
        expected_fields = {
            "enabled",
            "battery_settings",
            "periods",
        }

        if set(message) != expected_fields:
            raise ValueError("Invalid Time of Use fields.")

        enabled_data = message["enabled"]

        if not isinstance(enabled_data, dict):
            raise TypeError("'enabled' must be an object.")

        # Use current battery specifications when validating requested settings.
        battery_settings = BatterySettings.from_register_map()

        periods_data = message["periods"]

        if not isinstance(periods_data, list):
            raise TypeError("'periods' must be a list.")

        if len(periods_data) != 6:
            raise ValueError("Time of Use must contain exactly six periods.")

        if not all(isinstance(period, dict) for period in periods_data):
            raise TypeError("Each period must be an object.")

        periods = cast(
            TimeOfUsePeriods,
            tuple(TimeOfUse_Period.deserialize(period) for period in periods_data),
        )

        return cls(
            periods=periods,
            enabled=TimeOfUse_Enabled.deserialize(enabled_data),
            battery_settings=battery_settings,
        )

    @classmethod
    def from_register_map(cls) -> Self:
        """Construct the complete schedule from current register values."""
        periods = cast(
            TimeOfUsePeriods,
            tuple(TimeOfUse_Period.from_register_map(period) for period in range(1, 7)),
        )

        return cls(
            periods=periods,
            enabled=TimeOfUse_Enabled.from_register_map(),
            battery_settings=BatterySettings.from_register_map(),
        )

    async def write_registers(
        self,
        coordinator: SolArkCoordinator,
    ) -> bool:
        """Write and verify the Time of Use schedule."""
        return await self.Writer(self, coordinator).write_time_of_use_registers()

    class Writer:
        """Write and verify a requested Time of Use schedule."""

        def __init__(
            self,
            requested: TimeOfUse,
            coordinator: SolArkCoordinator,
        ) -> None:
            """Initialize the writer with requested and current values."""
            self.requested = requested
            self.coordinator = coordinator
            self.current = TimeOfUse.from_register_map()

        @property
        def has_enabled_changes(self) -> bool:
            """Return whether the enablement settings have changed."""
            return self.requested.enabled.serialize() != self.current.enabled.serialize()

        @property
        def has_period_changes(self) -> bool:
            """Return whether any period settings have changed."""
            return any(
                requested.serialize() != current.serialize()
                for requested, current in zip(
                    self.requested.periods,
                    self.current.periods,
                    strict=True,
                )
            )

        def _enabled_matches(self) -> bool:
            """Return whether the enablement settings match."""
            return self.requested.enabled.serialize() == self.current.enabled.serialize()

        def _periods_match(self) -> bool:
            """Return whether all period settings match."""
            return all(
                requested.serialize() == current.serialize()
                for requested, current in zip(
                    self.requested.periods,
                    self.current.periods,
                    strict=True,
                )
            )

        # TODO - Make this singular. Registers 297-310 are the only multi-register values that are read-write.
        async def _write_registers(
            self,
            current_values: list[RegisterValues],
            new_values: list[RegisterValues],
        ) -> bool:
            """Write register entries, or log the proposed writes when disabled."""
            if len(current_values) != len(new_values):
                raise ValueError("Current and requested register layouts do not match.")

            for current, new in zip(current_values, new_values, strict=True):
                if current.entry.address != new.entry.address:
                    raise ValueError("Current and requested register layouts do not match.")

            if not DEV_WRITING_TO_REGISTERS_ALLOWED:
                _LOGGER.info(
                    "Register writing is disabled. Suppressing %s register writes.",
                    len(new_values),
                )

                for current, new in zip(current_values, new_values, strict=True):
                    _LOGGER.debug(
                        "Suppressed register write at address %s:\n  Current values: %s\n  Requested values: %s",
                        new.entry.address,
                        current.values,
                        new.values,
                    )

                return True

            if not await self.coordinator.async_write_registers(new_values):
                return False

            return True

        async def _write_enabled_register(self) -> bool:
            """Write the Time of Use enablement register."""
            entry = SolArkRegisterMap.TIMEOFUSE_ENABLED_RAW

            current_value = entry.get_register_values(self.current.enabled.register_value)
            new_value = entry.get_register_values(self.requested.enabled.register_value)

            return await self._write_registers([current_value], [new_value])

        async def _write_period_registers(self) -> bool:
            """Write all six Time of Use periods."""
            current_registers = sorted(
                (register for period in self.current.periods for register in period.get_writable_register_values()),
                key=lambda register: register.entry.address,
            )

            new_registers = sorted(
                (register for period in self.requested.periods for register in period.get_writable_register_values()),
                key=lambda register: register.entry.address,
            )

            current_addresses = [register.entry.address for register in current_registers]
            new_addresses = [register.entry.address for register in new_registers]

            if current_addresses != new_addresses:
                raise ValueError("Current and requested register layouts do not match.")

            if not new_registers:
                raise ValueError("No Time of Use period registers are available to write.")

            return await self._write_registers(current_registers, new_registers)

        async def write_time_of_use_registers(self) -> bool:
            """Write changed settings and verify them against register readback."""
            enabled_changed = self.has_enabled_changes
            periods_changed = self.has_period_changes

            if not enabled_changed and not periods_changed:
                return True

            if enabled_changed and not await self._write_enabled_register():
                return False

            if periods_changed and not await self._write_period_registers():
                return False

            # Refresh the coordinator to read the registers back.
            await self.coordinator.async_refresh_time_of_use_registers()

            self.current = TimeOfUse.from_register_map()

            self._verify()

            return True

        def _verify(self) -> None:
            """Verify readback values against the requested settings."""
            discrepancies: list[str] = []

            if not self._enabled_matches():
                discrepancies.append(
                    "Time of Use enablement mismatch:\n"
                    f"  Requested: {self.requested.enabled.serialize()}\n"
                    f"  Read back: {self.current.enabled.serialize()}"
                )

            for requested, current in zip(
                self.requested.periods,
                self.current.periods,
                strict=True,
            ):
                if requested.serialize() != current.serialize():
                    discrepancies.append(
                        f"Time of Use period {requested.period} mismatch:\n"
                        f"  Requested: {requested.serialize()}\n"
                        f"  Read back: {current.serialize()}"
                    )

            if discrepancies:
                message = "Time of Use register verification failed:\n" + "\n".join(discrepancies)
                _LOGGER.error(message)
                raise RuntimeError(message)
