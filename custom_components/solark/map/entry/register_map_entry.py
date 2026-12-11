"""Base class for all register read map entries."""

from abc import ABC, abstractmethod

from ..._entity_description.sensor_entity_description import SolArkSensorEntityDescription
from .map_entry import MapEntry
from .map_entry_data_type import SensorValueType


class RegisterMapEntry[TSensorValue: SensorValueType](MapEntry[SolArkSensorEntityDescription, TSensorValue], ABC):
    """Base register-based entry class."""

    ENTITY_DESCRIPTION_CLS = SolArkSensorEntityDescription

    address: int
    enabled: bool = False

    def __init__(
        self,
        address: int,
        key: str,
        name: str,
        **kwargs,
    ) -> None:
        """Initialize a register-backed entry."""
        super().__init__(key, name, **kwargs)

        self.address = address

    def unique_id(self, config_name: str) -> str:
        """Return a unique ID for this entry."""
        return f"{config_name}_{self.key}"

    @property
    @abstractmethod
    def register_length(self) -> int:
        """Return the number of Modbus registers to read."""

    def _validate(self) -> None:
        # RegisterEntry must have non-negative address
        if self.address < 0:
            raise ValueError(f"RegisterEntry {self._entity_description.key}: address must be >= 0")
