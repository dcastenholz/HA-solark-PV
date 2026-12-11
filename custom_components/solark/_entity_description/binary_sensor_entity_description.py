"""Binary sensor entity descriptions for SolArk."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar

from homeassistant.components.binary_sensor import BinarySensorEntityDescription

from ..map.entry.binary_sensor_entity_type import BinarySensorClass
from .entity_description_mixin import SolArkEntityDescriptionMixin

if TYPE_CHECKING:
    from ..map.entry.binary_sensor_entry import BaseBinarySensorMapEntry  # noqa: F401


# ----------------------------------
# Sensor Entity Description
# ----------------------------------
@dataclass(kw_only=True, frozen=True)
class SolArkBinarySensorEntityDescription(
    SolArkEntityDescriptionMixin["BaseBinarySensorMapEntry"],
    BinarySensorEntityDescription,
):
    """SolArk-specific sensor description."""

    sensor_class: BinarySensorClass = BinarySensorClass.DEFAULT_BINARYSENSOR

    # TODO - Is this needed at all???
    description: str | None = None

    passthrough_options: ClassVar[frozenset[str]] = SolArkEntityDescriptionMixin.passthrough_options | {
        "description",
    }
