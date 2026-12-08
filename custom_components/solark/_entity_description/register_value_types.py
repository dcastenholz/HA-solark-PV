"""Register value type aliases for SolArk."""

import datetime as dt
from typing import Any, Protocol

from homeassistant.helpers.entity import EntityDescription

# Value types
type NumericValue = int | float
type SensorValue = int | float | str | dt.datetime | None
type KeyValue = int | str | bool
type RegisterValue = int

# Generic type constraints
type SensorValueType = int | float | str | bool
type NumericRegisterValueType = int | float | str
type MappedSensorValueType = int | str | bool


class EntityDescriptionFactory[TEntityDescription: EntityDescription, EntryT: type[Any]](Protocol):
    """Protocol for factories that create entity descriptions from entry options."""

    @classmethod
    def from_kwargs(
        cls,
        *,
        key: str,
        name: str | None,
        entry_class: EntryT,
        opts: dict[str, Any],
    ) -> TEntityDescription:
        """Create an entity description from entry configuration."""
        ...


type EntityDescriptionFactoryType = type[EntityDescriptionFactory[EntityDescription, type[Any]]]
