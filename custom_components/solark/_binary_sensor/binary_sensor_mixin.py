"""Dynamic icon lookup for Sol-Ark binary sensor entries."""

from .._entity_description.binary_sensor_entity_description import SolArkBinarySensorEntityDescription


# TODO - Combine with SensorMixin to reduce code duplication. Possibly use a generic type for the value type.
class BinarySensorMixin:
    """Mixin for binary sensor entities."""

    ENTITY_DESCRIPTION_CLS = SolArkBinarySensorEntityDescription

    # Dynamic maps let entry classes override an icon for specific values.
    # TODO - Handle any required None value icons in all subclasses for unavailable values.
    DynamicIcon: dict[bool, str] | None = None

    @classmethod
    def _get_dynamic_icon(cls, lookup_map_key: bool) -> str | None:
        """Return the dictionary entry for the given key if DynamicIcon is configured."""
        dynamic_icon = cls.DynamicIcon
        if not dynamic_icon:
            return None

        if lookup_map_key is None:
            raise ValueError(f"Value {lookup_map_key!r} is None. DynamicIcon keys: {list(dynamic_icon.keys())}") from None

        try:
            return dynamic_icon[lookup_map_key]
        except KeyError:
            raise ValueError(f"Value {lookup_map_key!r} not valid for DynamicIcon keys: {list(dynamic_icon.keys())}") from None

    @classmethod
    def dynamic_icon(cls, lookup_map_key: bool) -> str | None:
        """Return a dynamic icon for the value if one is configured."""
        entry = cls._get_dynamic_icon(lookup_map_key)
        return entry or None
