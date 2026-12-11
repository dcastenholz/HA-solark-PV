"""Base entity description behavior for SolArk."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, ClassVar, Self


@dataclass(kw_only=True, frozen=True)
class SolArkEntityDescriptionMixin[TEntry]:
    """Shared Sol-Ark entity description behavior."""

    exclude_from_recorder: bool = False
    should_poll: bool = True
    entry_class: type[TEntry]
    name_prefix: str = ""

    # Options accepted by all Sol-Ark entity descriptions.
    passthrough_options: ClassVar[frozenset[str]] = frozenset(
        {
            "exclude_from_recorder",
            "should_poll",
            "name_prefix",
            "icon",
            "entity_registry_enabled_default",
            "entity_category",
            "device_class",
            "sensor_class",
        }
    )

    @classmethod
    def from_kwargs(
        cls,
        key: str,
        name: str,
        entry_class: type[TEntry],
        opts: Mapping[str, Any],
    ) -> Self:
        """Create an entity description from entry options."""

        kwargs = {
            "key": key,
            "name": name,
            "entry_class": entry_class,
            **{key: value for key, value in opts.items() if key in cls.passthrough_options and value is not None},
        }

        kwargs.update(cls._additional_kwargs(opts))

        return cls(**kwargs)

    @classmethod
    def _additional_kwargs(
        cls,
        opts: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Return additional description-specific keyword arguments."""
        return {}
