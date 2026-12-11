"""Base class for all map entries."""

from collections.abc import Callable
import logging
from typing import TYPE_CHECKING, Any, Protocol, Self, TypedDict, Unpack

from homeassistant.const import EntityCategory
from homeassistant.helpers.entity import EntityDescription

from .map_entry_data_type import NumericValue, SensorValueType

if TYPE_CHECKING:
    from ...data import SolArkData

_LOGGER = logging.getLogger(__name__)


class MapEntry_OptionalArgs(TypedDict, total=False):
    """Optional keyword arguments shared by all map entries."""

    icon: str
    entity_registry_enabled_default: bool
    entity_category: EntityCategory
    description: str
    exclude_from_recorder: bool
    should_poll: bool

    set_sensor_value: Callable[[Any, SolArkData], None]


# TODO - Combine with base map_entry class.
class EntityDescriptionFactory[TEntityDescription: EntityDescription](Protocol):
    """Protocol for entity description factories."""

    @classmethod
    def from_kwargs(
        cls,
        *,
        key: str,
        name: str,
        entry_class: type[Any],
        opts: dict[str, Any],
    ) -> TEntityDescription:
        """Create an entity description from entry configuration."""
        ...


class MapEntry[
    TEntityDescription: EntityDescription,
    TSensorValue: SensorValueType,
]:
    """Base class for all sensor and binary sensor map entries."""

    DEFAULTS: dict[str, Any] = {
        "exclude_from_recorder": False,
        "entity_registry_enabled_default": False,
    }

    ENTITY_DESCRIPTION_CLS: type[EntityDescriptionFactory[TEntityDescription]]

    DynamicIcon: dict[TSensorValue, str] | None = None

    _merged_defaults: dict[str, Any]
    _entity_description: TEntityDescription
    _sensor_value: TSensorValue | None = None

    key: str
    name: str
    opts: dict[str, Any]

    set_sensor_value: Callable[[Self, SolArkData], None] | None

    def __init__(
        self,
        key: str,
        name: str,
        **kwargs: Unpack[MapEntry_OptionalArgs],
    ) -> None:
        """Initialize the map entry."""
        self.key = key
        self.name = name

        # Merge DEFAULTS with supplied keyword arguments.
        self.opts = {**self._merged_defaults, **kwargs}

        self.set_sensor_value = self.opts.get("set_sensor_value")

        self._entity_description = self._create_entity_description()

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Merge defaults from the inheritance chain."""
        super().__init_subclass__(**kwargs)

        merged: dict[str, Any] = {}

        for base in reversed(cls.mro()):
            defaults = getattr(base, "DEFAULTS", None)
            if defaults:
                merged.update(defaults)

        cls._merged_defaults = merged

    # -----------------------------
    # Entity description
    # -----------------------------
    @property
    def entity_description(self) -> TEntityDescription:
        """Return the entity description for this entry."""
        return self._entity_description

    @entity_description.setter
    def entity_description(self, value: TEntityDescription) -> None:
        """Set the entity description for this entry."""
        self._entity_description = value

    def _create_entity_description(self) -> TEntityDescription:
        """Create the entity description using the configured factory."""
        return self.ENTITY_DESCRIPTION_CLS.from_kwargs(
            key=self.key,
            name=self.name,
            entry_class=type(self),
            opts=self.opts,
        )

    # -----------------------------
    # Sensor value
    # -----------------------------
    @property
    def sensor_value(self) -> TSensorValue | None:
        """Return the processed sensor value."""
        return self._sensor_value

    @sensor_value.setter
    def sensor_value(self, value: TSensorValue) -> None:
        """Set the processed sensor value."""
        self._sensor_value = value

    def calc_sensor_value(self, runtime_data: SolArkData) -> None:
        """Overridable method to calculate and store this entry's sensor value."""
        _ = runtime_data

    def process_sensor_value(self, runtime_data: SolArkData) -> None:
        """Process this entry's sensor value using a custom hook or default logic."""
        if self.set_sensor_value is not None:
            self.set_sensor_value(self, runtime_data)
        else:
            self.calc_sensor_value(runtime_data)

    @classmethod
    def _get_dynamic_entry(cls, lookup_map_key: TSensorValue | None) -> str | None:
        """Return the dictionary entry for the given key."""
        dynamic_icon = cls.DynamicIcon

        if not dynamic_icon:
            return None

        if lookup_map_key is None:
            _LOGGER.warning(
                "Cannot look up dynamic icon for None in %s. Valid keys: %s",
                cls.__name__,
                list(dynamic_icon.keys()),
            )
            return None

        try:
            return dynamic_icon[lookup_map_key]
        except KeyError:
            raise ValueError(f"Value {lookup_map_key!r} not valid for DynamicIcon keys: {list(dynamic_icon.keys())}") from None

    @classmethod
    def dynamic_icon(cls, lookup_map_key: TSensorValue | None) -> str | None:
        """Return a dynamic icon for the given value."""
        return cls._get_dynamic_entry(lookup_map_key) or None

    # -----------------------------
    # Validation
    # -----------------------------
    def _validate(self) -> None:
        """Validation hook for subclasses."""
        return

    # -----------------------------
    # Numeric helpers
    # -----------------------------
    def _get_numeric(self) -> NumericValue:
        """Return the sensor value as a numeric value."""
        if isinstance(self.sensor_value, (int, float)):
            return self.sensor_value

        raise TypeError(f"Non-numeric register_value for {self._entity_description.key}: {self.sensor_value}")

    def __add__(self, other: MapEntry | NumericValue) -> NumericValue:
        """Return the numeric sum of this entry and another value."""
        left = self._get_numeric()

        if isinstance(other, MapEntry):
            return left + other._get_numeric()

        if isinstance(other, (int, float)):
            return left + other

        return NotImplemented

    def __radd__(self, other: NumericValue) -> NumericValue:
        """Return the sum when this entry is the right-hand operand."""
        if isinstance(other, (int, float)):
            return other + self._get_numeric()

        return NotImplemented

    def __int__(self) -> int:
        """Return this entry's numeric value as an integer."""
        return int(self._get_numeric())

    def __float__(self) -> float:
        """Return this entry's numeric value as a float."""
        return float(self._get_numeric())

    def split_bytes_uint16(self) -> tuple[int, int]:
        """Split a UINT16 into two 8-bit integers (high byte, low byte)."""
        value = int(self)

        if not 0 <= value <= 0xFFFF:
            raise ValueError("Value must be in range 0..65535 (UINT16)")

        return (value >> 8) & 0xFF, value & 0xFF
