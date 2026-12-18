"""Sensor class types for SolArk."""

from enum import Enum, auto


# TODO - Can we just set the class in the map entry???
class SensorClass(Enum):
    """Sensor implementation classes."""

    BATTERY_MEASUREMENT_MODE = auto()
    CONFIG = auto()
    COORDINATOR = auto()
    DATETIME = auto()
    ENABLED_DISABLED = auto()
    GENERATOR_RELAY = auto()
    GRID_RELAY = auto()
    METRICS = auto()
    STATIC_VALUE = auto()
    TIME_OF_USE_CHARGE_SELL = auto()
    TIME_OF_USE_TIME = auto()
