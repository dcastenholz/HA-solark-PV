"""Helpers for validating and requiring specific data types."""


@staticmethod
def require_int(name: str, value: object) -> int:
    """Validate and return an integer value."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"'{name}' must be an integer.")

    return value


@staticmethod
def require_bool(name: str, value: object) -> bool:
    """Validate and return a boolean value."""
    if not isinstance(value, bool):
        raise TypeError(f"'{name}' must be a boolean.")

    return value


@staticmethod
def require_float(name: str, value: object) -> float:
    """Validate and return a floating-point value."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"'{name}' must be a number.")

    return float(value)
