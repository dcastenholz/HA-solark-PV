"""Binary sensor entity types for SolArk."""

# TODO - Use Enum instead?
from enum import StrEnum, auto


class BinarySensorClass(StrEnum):
    """Available SolArk binary sensor entity types."""

    DEFAULT_BINARYSENSOR = auto()
    BINARYSENSOR_SUCCESS_FAILURE = auto()
    BINARYSENSOR_ENABLED_DISABLED = auto()
