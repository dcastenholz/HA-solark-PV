"""Binary sensor entity descriptions for SolArk."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar

from homeassistant.components.binary_sensor import BinarySensorEntityDescription

from ..map.entry.binary_sensor_class import BinarySensorClass
from .entity_description_mixin import EntityDescriptionMixin

if TYPE_CHECKING:
    from ..map.entry.binary_sensor_map_entry import BinarySensorMapEntry  # noqa: F401


# ----------------------------------
# Sensor Entity Description
# ----------------------------------
@dataclass(kw_only=True, frozen=True)
class SolArkBinarySensorEntityDescription(
    EntityDescriptionMixin["BinarySensorMapEntry"],
    BinarySensorEntityDescription,
):
    """SolArk-specific sensor description."""

    sensor_class: BinarySensorClass = BinarySensorClass.DEFAULT_BINARYSENSOR

    # TODO - Is this needed at all???
    description: str | None = None

    passthrough_options: ClassVar[frozenset[str]] = EntityDescriptionMixin.passthrough_options | {
        "description",
    }
