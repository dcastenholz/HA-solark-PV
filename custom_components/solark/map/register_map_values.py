"""Store register values independently for each register map instance."""

from typing import cast

from .entry.map_entry_data_type import SensorValueType
from .entry.register_map_entry import RegisterMapEntry
from .map_values import MapValues


class RegisterMapValues(
    MapValues[RegisterMapEntry[SensorValueType], SensorValueType],
):
    """Manage instance-specific values for register map entries."""

    def get[T: SensorValueType](self, entry: RegisterMapEntry[T]) -> T | None:
        """Return the stored value for a register entry."""
        return cast(T | None, self._get(entry))

    def require[T: SensorValueType](
        self,
        entry: RegisterMapEntry[T],
    ) -> T:
        """Return the stored value for a register entry, raising if unavailable."""
        value = self._get(entry)

        if value is None:
            raise RuntimeError(f"Developer review required: should a missing register value return None instead? Entry: {entry}")

        return cast(T, value)

    def set[T: SensorValueType](self, entry: RegisterMapEntry[T], value: T) -> None:
        """Store the value for a register entry."""
        self._set(entry, value)
