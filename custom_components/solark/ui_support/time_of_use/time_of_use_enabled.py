"""Time of Use schedule enablement data model."""

from dataclasses import dataclass

from ...data import SolArkData
from ...maps.solark_register_map import SolArkRegisterMap
from ...maps.solark_sensor_map import SolArkSensorMap
from ..helpers.require import require_bool


@dataclass(slots=True)
class TimeOfUse_Enabled:
    """Represent the master Time of Use setting and individual weekday settings."""

    # TODO - Very un-DRY
    enabled: bool

    monday_enabled: bool
    tuesday_enabled: bool
    wednesday_enabled: bool
    thursday_enabled: bool
    friday_enabled: bool
    saturday_enabled: bool
    sunday_enabled: bool

    def __post_init__(self) -> None:
        """Validate all enablement settings."""
        for name, value in self.serialize().items():
            if not isinstance(value, bool):
                raise TypeError(f"'{name}' must be a boolean.")

    @property
    def enabled_days(self) -> tuple[str, ...]:
        """Return the names of the enabled weekdays."""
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

    def serialize(self) -> dict[str, bool]:
        """Serialize all enablement settings."""
        return {
            "enabled": self.enabled,
            "monday_enabled": self.monday_enabled,
            "tuesday_enabled": self.tuesday_enabled,
            "wednesday_enabled": self.wednesday_enabled,
            "thursday_enabled": self.thursday_enabled,
            "friday_enabled": self.friday_enabled,
            "saturday_enabled": self.saturday_enabled,
            "sunday_enabled": self.sunday_enabled,
        }

    @classmethod
    def deserialize(cls, message: dict[str, object]) -> TimeOfUse_Enabled:
        """Deserialize and validate enablement settings."""
        return cls(
            enabled=require_bool("enabled", message["enabled"]),
            monday_enabled=require_bool("monday_enabled", message["monday_enabled"]),
            tuesday_enabled=require_bool("tuesday_enabled", message["tuesday_enabled"]),
            wednesday_enabled=require_bool("wednesday_enabled", message["wednesday_enabled"]),
            thursday_enabled=require_bool("thursday_enabled", message["thursday_enabled"]),
            friday_enabled=require_bool("friday_enabled", message["friday_enabled"]),
            saturday_enabled=require_bool("saturday_enabled", message["saturday_enabled"]),
            sunday_enabled=require_bool("sunday_enabled", message["sunday_enabled"]),
        )

    @classmethod
    def from_register_map(cls, runtime_data: SolArkData) -> TimeOfUse_Enabled:
        """Construct enablement settings from the current sensor map."""
        return cls(
            enabled=require_bool("enabled", runtime_data.get_map_value(SolArkSensorMap.TIMEOFUSE_ENABLED)),
            monday_enabled=require_bool("monday_enabled", runtime_data.get_map_value(SolArkSensorMap.TIMEOFUSE_ENABLED_MONDAY)),
            tuesday_enabled=require_bool("tuesday_enabled", runtime_data.get_map_value(SolArkSensorMap.TIMEOFUSE_ENABLED_TUESDAY)),
            wednesday_enabled=require_bool("wednesday_enabled", runtime_data.get_map_value(SolArkSensorMap.TIMEOFUSE_ENABLED_WEDNESDAY)),
            thursday_enabled=require_bool("thursday_enabled", runtime_data.get_map_value(SolArkSensorMap.TIMEOFUSE_ENABLED_THURSDAY)),
            friday_enabled=require_bool("friday_enabled", runtime_data.get_map_value(SolArkSensorMap.TIMEOFUSE_ENABLED_FRIDAY)),
            saturday_enabled=require_bool("saturday_enabled", runtime_data.get_map_value(SolArkSensorMap.TIMEOFUSE_ENABLED_SATURDAY)),
            sunday_enabled=require_bool("sunday_enabled", runtime_data.get_map_value(SolArkSensorMap.TIMEOFUSE_ENABLED_SUNDAY)),
        )

    def register_value(self, runtime_data: SolArkData) -> int:
        """Return the combined enablement register value."""
        current_value = runtime_data.get_map_value(SolArkRegisterMap.TIMEOFUSE_ENABLED_RAW)

        if not isinstance(current_value, int):
            raise ValueError("Current Time of Use enablement register value is unavailable.")  # noqa: TRY004

        enabled_values = (
            self.enabled,
            self.monday_enabled,
            self.tuesday_enabled,
            self.wednesday_enabled,
            self.thursday_enabled,
            self.friday_enabled,
            self.saturday_enabled,
            self.sunday_enabled,
        )

        new_value = sum(int(enabled) << bit for bit, enabled in enumerate(enabled_values))

        # Preserve register bits not used by the Time of Use settings.
        return new_value | (current_value & ~0xFF)
