"""Shared dynamic value and icon lookup for Sol-Ark sensor entries."""

from .._entity_description.sensor_entity_description import SolArkSensorEntityDescription
from ..map.entry.map_entry_data_type import SensorValueType


class SensorMixin[TSensorValue: SensorValueType]:
    """Mixin for sensor entities."""

    ENTITY_DESCRIPTION_CLS = SolArkSensorEntityDescription

    # Dynamic maps let entry classes convert raw values to custom display values and icons.
    DynamicIcon: dict[TSensorValue, str] | None = None

    @classmethod
    def _get_dynamic_entry(cls, lookup_map_key: TSensorValue | None) -> str | None:
        """Return the dictionary entry for the given key if DynamicIcon is configured."""
        dynamic_icon = cls.DynamicIcon
        if not dynamic_icon:
            return None

        if lookup_map_key is None:
            return None

        try:
            return dynamic_icon[lookup_map_key]
        except KeyError:
            raise ValueError(f"Value {lookup_map_key!r} not valid for DynamicIcon keys: {list(dynamic_icon.keys())}") from None

    @classmethod
    def dynamic_icon(cls, lookup_map_key: TSensorValue | None) -> str | None:
        """Return a dynamic icon, raising if a configured map lacks the value."""
        entry = cls._get_dynamic_entry(lookup_map_key)
        return entry or None
