"""Base class for all map entries."""

from collections.abc import Callable
import logging
from typing import TYPE_CHECKING, Any, Protocol, Self, TypedDict, Unpack, cast, overload

from homeassistant.const import EntityCategory
from homeassistant.helpers.entity import EntityDescription

from ..map_values import MapValues
from .map_entry_data_type import SensorValueType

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


class _MapInstance(Protocol):
    """Protocol for map instances that own map values."""

    @property
    def values(self) -> object: ...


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

    key: str
    name: str
    opts: dict[str, Any]

    owner: type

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

    def __set_name__(self, owner: type, name: str) -> None:
        """Record the map class that owns this entry."""
        self.owner = owner

    # -----------------------------
    # Descriptor
    # -----------------------------
    @overload
    def __get__(
        self,
        instance: None,
        owner: type[Any] | None = None,
    ) -> Self: ...

    @overload
    def __get__(
        self,
        instance: None,
        owner: type[Any] | None = None,
    ) -> Self: ...

    @overload
    def __get__(
        self,
        instance: _MapInstance,
        owner: type[Any] | None = None,
    ) -> TSensorValue | None: ...

    def __get__(
        self,
        instance: _MapInstance | None,
        owner: type[Any] | None = None,
    ) -> Self | TSensorValue | None:
        if instance is None:
            return self

        values = cast(MapValues[Any, Any], instance.values)
        return cast(TSensorValue | None, values._get(self))

    def __set__(self, instance: _MapInstance, value: TSensorValue) -> None:
        values = cast(MapValues[Any, Any], instance.values)
        values._set(self, value)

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
    # Sensor value processing
    # -----------------------------
    def calc_sensor_value(
        self,
        runtime_data: SolArkData,
    ) -> None:
        """Overridable method to calculate and store this entry's sensor value."""
        _ = runtime_data

    def process_sensor_value(
        self,
        runtime_data: SolArkData,
    ) -> None:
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
