"""Sensor entity descriptions for SolArk."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
import math
from typing import TYPE_CHECKING, Any, ClassVar

from homeassistant.components.sensor import SensorEntityDescription
from homeassistant.const import (
    PERCENTAGE,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfTemperature,
)

from .._sensor.sensor_class import SensorClass
from .entity_description_mixin import SolArkEntityDescriptionMixin

if TYPE_CHECKING:
    from ..map.entry.sensor_entry import BaseSensorEntry  # noqa: F401


# ----------------------------------
# Native Unit of Measurement Enum
# ----------------------------------
class NativeUnit(Enum):
    """Native units used by SolArk sensors."""

    KWH = UnitOfEnergy.KILO_WATT_HOUR
    WATT = UnitOfPower.WATT
    V = UnitOfElectricPotential.VOLT
    A = UnitOfElectricCurrent.AMPERE
    AH = "Ah"
    CELSIUS = UnitOfTemperature.CELSIUS
    PERCENT = PERCENTAGE
    HZ = UnitOfFrequency.HERTZ


# ----------------------------------
# Sensor Entity Description
# ----------------------------------
@dataclass(kw_only=True, frozen=True)
class SolArkSensorEntityDescription(
    SolArkEntityDescriptionMixin["BaseSensorEntry"],
    SensorEntityDescription,
):
    """SolArk-specific sensor description."""

    sensor_class: SensorClass = SensorClass.COORDINATOR

    passthrough_options: ClassVar[frozenset[str]] = SolArkEntityDescriptionMixin.passthrough_options | {
        "state_class",
    }

    @classmethod
    def _additional_kwargs(
        cls,
        opts: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Return additional sensor-specific keyword arguments."""

        kwargs: dict[str, Any] = {}

        # -----------------------------
        # Derive suggested display precision from scale
        # -----------------------------
        scale = opts.get("scale")

        # Inject an appropriate display precision based on the scale.
        # TODO - Convert scale to be a power of 10. This will become trivial.
        if isinstance(scale, (int, float)) and scale not in (0, 1):
            try:
                precision = max(0, round(-math.log10(scale)))
                kwargs["suggested_display_precision"] = precision
            except ValueError, OverflowError:
                pass  # ignore invalid scale

        # -----------------------------
        # Unit handling
        # -----------------------------
        unit = opts.get("native_unit")
        if unit is not None:
            kwargs["native_unit_of_measurement"] = unit.value

        return kwargs
