"""Shared entity description behavior for Sol-Ark map entries."""

from typing import Any, Protocol

from homeassistant.helpers.entity import EntityDescription

from .register_value_types import SensorValueType


class EntityDescriptionMixin[TEntityDescription: EntityDescription, TSensorValue: SensorValueType]:
    """Mixin for entities with entity descriptions."""

    _entity_description: TEntityDescription
    key: str
    name: str = ""
    opts: dict[str, Any]

    ENTITY_DESCRIPTION_CLS: type[EntityDescriptionFactory[TEntityDescription, type[Any]]]

    # -----------------------------
    # Entity access
    # -----------------------------
    @property
    def entity_description(self) -> TEntityDescription:
        """Return the entity description for this entry."""
        return self._entity_description

    @entity_description.setter
    def entity_description(self, value: TEntityDescription) -> None:
        """Set the entity description for this entry."""
        self._entity_description = value

    def _create_entity_description(self) -> Any:
        """Subclasses must construct the entity description."""
        return self.ENTITY_DESCRIPTION_CLS.from_kwargs(
            key=self.key,
            name=self.name,
            entry_class=type(self),
            opts=self.opts,
        )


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
