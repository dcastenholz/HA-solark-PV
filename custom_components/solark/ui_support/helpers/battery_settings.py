"""Battery settings data model."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Self

from .require import require_float, require_int

if TYPE_CHECKING:
    from ...data import SolArkData


@dataclass(frozen=True, slots=True)
class BatterySettings:
    """Represent battery specifications used by Time of Use settings."""

    battery_measurement_mode: int
    max_charge_current: int
    max_discharge_current: int
    battery_low_soc: int
    battery_low_voltage: float

    @property
    def max_operating_voltage(self) -> float:
        """Return the maximum battery operating voltage."""
        return 59.00

    @property
    def min_operating_voltage(self) -> float:
        """Return the minimum battery operating voltage."""
        return 43.00

    @property
    def max_charge_power(self) -> int:
        """Return the maximum permitted battery charging power in watts."""
        return int(self.max_charge_current * self.min_operating_voltage) // 100 * 100

    @property
    def max_sell_power(self) -> int:
        """Return the maximum permitted battery selling power in watts."""
        return int(self.max_discharge_current * self.min_operating_voltage) // 100 * 100

    def __post_init__(self) -> None:
        """Validate battery specifications."""
        if isinstance(self.battery_measurement_mode, bool) or not isinstance(self.battery_measurement_mode, int):
            raise TypeError("Battery measurement mode must be an integer.")

        if isinstance(self.max_charge_current, bool) or not isinstance(self.max_charge_current, int):
            raise TypeError("Maximum battery charge current must be an integer.")

        if isinstance(self.max_discharge_current, bool) or not isinstance(self.max_discharge_current, int):
            raise TypeError("Maximum battery discharge current must be an integer.")

        if self.max_charge_current < 0:
            raise ValueError("Maximum battery charge current cannot be negative.")

        if self.max_discharge_current < 0:
            raise ValueError("Maximum battery discharge current cannot be negative.")

    @classmethod
    def from_register_map(cls, runtime_data: SolArkData) -> Self:
        """Construct BatterySettings from current sensor and register values."""
        from ...maps.solark_register_map import SolArkRegisterMap  # noqa: PLC0415
        from ...maps.solark_sensor_map import SolArkSensorMap  # noqa: PLC0415

        return cls(
            battery_measurement_mode=require_int("battery_measurement_mode", runtime_data.get_map_value(SolArkSensorMap.BATT_MEASURE_MODE)),
            max_charge_current=require_int("max_charge_current", runtime_data.get_map_value(SolArkRegisterMap.BATT_MAX_CHARGE_C)),
            max_discharge_current=require_int("max_discharge_current", runtime_data.get_map_value(SolArkRegisterMap.BATT_MAX_DISCHARGE_C)),
            battery_low_soc=require_int("battery_low_soc", runtime_data.get_map_value(SolArkRegisterMap.BATT_LOW_SOC)),
            battery_low_voltage=require_float("battery_low_voltage", runtime_data.get_map_value(SolArkRegisterMap.BATT_LOW_V)),
        )

    def serialize(self) -> dict[str, int]:
        """Serialize the calculated battery power limits."""
        return {
            "battery_measurement_mode": self.battery_measurement_mode,
            "max_charge_power": self.max_charge_power,
            "max_sell_power": self.max_sell_power,
        }

    # For now, the BatterySettings class is used to pass the UI the values. It is read-only, so no deserialize method is required.
    # @classmethod
    # def deserialize(
    #     cls,
    #     data: dict[str, object],
    # ) -> Self:
    #     """Deserialize and validate the battery settings."""
    #     if not isinstance(data, dict):
    #         raise TypeError("Battery Settings data must be an object.")

    #     expected_fields = {
    #         "battery_measurement_mode",
    #         "max_charge_power",
    #         "max_sell_power",
    #     }

    #     if set(data) != expected_fields:
    #         raise ValueError("Invalid Battery Settings fields.")

    #     return cls(
    #         # We are not using the deserialized battery_measurement_mode value. This means that the UI cannot change it here.
    #         battery_measurement_mode=require_int("battery_measurement_mode", SolArkSensorMap.BATT_MEASURE_MODE.sensor_value),
    #         max_charge_current=require_int("max_charge_power", data["max_charge_power"]),
    #         max_discharge_current=require_int("max_discharge_power", data["max_discharge_power"]),
    #         nominal_voltage=require_float("nominal_voltage", SolArkRegisterMap.BATT_V.sensor_value),
    #     )
