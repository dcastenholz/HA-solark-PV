"""Shared entity description behavior for Sol-Ark map entries."""

from typing import Any

from homeassistant.helpers.entity import EntityDescription

from .register_value_types import EntityDescriptionFactory, SensorValueType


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
