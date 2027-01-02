"""Register value type aliases for SolArk."""

import datetime as dt
from enum import Enum, auto

# Value types
type NumericValue = int | float
type SensorValue = int | float | str | dt.datetime | None
type KeyValue = int | str | bool
type RegisterValue = int

# Generic type constraints
type SensorValueType = int | float | str | bool | dt.datetime
type NumericRegisterValueType = int | float | str
type MappedSensorValueType = int | str | bool


# ----------------------------------
# Data Type Enum
# ----------------------------------
class DataType(Enum):
    """Supported Numeric register data types."""

    INT16 = auto()
    UINT16 = auto()
    INT32 = auto()
    UINT32 = auto()
    INT64 = auto()
    UINT64 = auto()
